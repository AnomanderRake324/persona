from collections.abc import Iterator
from dataclasses import asdict
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import delete as sql_delete
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .ai import AiRequest, DeepSeek, Provider
from .ai_budget import BudgetUsage
from .ai_storage import SavedNarrative, generate_narrative
from .auth import HASHER, RateLimits, current_owner, issue, revoke, verify_password
from .config import Settings
from .database import Answer, Assessment, Owner, connect, transactions, utcnow
from .http_security import READ_METHODS, HttpSecurity
from .lab import Artifact, Domain, SimulationRequest, benchmarks, get_curves, run_simulation
from .psychometrics.adaptations import adaptation_for
from .psychometrics.instrument import Instrument, registry
from .psychometrics.interpretation import build_interpretation
from .psychometrics.profile_strings import Locale, translate_profile
from .psychometrics.quality import describe_quality
from .psychometrics.scoring import keyed, score, validated_answers
from .report_pdf import report_pdf
from .research_storage import Consent, Withdrawal, contribute, withdraw
from .schemas import (
    AccountState,
    AssessmentResult,
    AssessmentState,
    AssessmentSummary,
    CreateAssessment,
    Credentials,
    InstrumentSummary,
    Question,
    Questions,
    WriteAnswers,
)


def instrument_or_404(name: str, version: str) -> tuple[Instrument, str]:
    selected = registry().get((name, version))
    if selected is None:
        raise HTTPException(404, "Instrument not available")
    return selected


def instrument_summary(bank: Instrument) -> InstrumentSummary:
    return InstrumentSummary(
        instrument=bank.instrument,
        version=bank.version,
        name=bank.name,
        framework=bank.framework,
        language="en",
        total=len(bank.items),
        source=bank.source,
        license=bank.license,
        order=bank.order,
    )


def bank_for(record: Assessment) -> Instrument:
    bank, digest = instrument_or_404(record.instrument, record.version)
    if digest != record.instrument_sha256:
        raise HTTPException(503, "The pinned instrument is unavailable")
    return bank


def assessment_summary(record: Assessment, answered: int) -> AssessmentSummary:
    return AssessmentSummary(
        id=record.id,
        language=record.language,
        adaptation_sha256=record.adaptation_sha256,
        instrument=record.instrument,
        version=record.version,
        created_at=record.created_at,
        finalized_at=record.finalized_at,
        total=len(bank_for(record).items),
        answered=answered,
        revision=record.revision,
    )


def answer_rows(db: Session, record: Assessment) -> dict[str, Answer]:
    return {row.item_id: row for row in db.scalars(select(Answer).where(Answer.assessment_id == record.id))}


def stored_result(record: Assessment) -> dict:
    if record.result is None:
        raise HTTPException(409, "Assessment is still in progress")
    return record.result


def result_payload(record: Assessment) -> dict:
    return {
        **stored_result(record),
        "questionnaire_language": record.language,
        "adaptation_sha256": record.adaptation_sha256,
    }


def create_app(settings: Settings | None = None, provider: Provider | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = connect(settings.database_url)
    research_engine = connect(settings.research_database_url) if settings.research_database_url else None
    limits = RateLimits()
    provider = (provider or DeepSeek.configured()) if settings.ai_enabled else None
    app = FastAPI(
        title="PERSONA",
        version="0.2.0",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.engine = engine
    app.add_middleware(HttpSecurity, settings=settings)
    router = APIRouter(prefix="/api/v1")

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_: Request, error: RequestValidationError) -> JSONResponse:
        fields = [{"location": list(x["loc"]), "code": x["type"]} for x in error.errors()]
        return JSONResponse({"detail": "Request validation failed", "fields": fields}, 422)

    def transaction(request: Request) -> Iterator[Session]:
        yield from transactions(engine, write=request.method not in READ_METHODS)

    # The alias is deliberately local to this app factory's database dependency.
    Db = Annotated[Session, Depends(transaction)]

    def owner_required(db: Session, request: Request) -> Owner:
        owner = current_owner(db, request, settings)
        if owner:
            return owner
        raise HTTPException(401, "Session required")

    def own_assessment(db: Session, request: Request, id: UUID, *, lock: bool = False) -> Assessment:
        owner = owner_required(db, request)
        statement = select(Assessment).where(Assessment.id == str(id), Assessment.owner_id == owner.id)
        record = db.scalar(statement.with_for_update() if lock else statement)
        if record is None:
            raise HTTPException(404, "Assessment not found")
        return record

    def account(owner: Owner | None) -> AccountState:
        return AccountState(
            username=owner.username if owner else None,
            ai_enabled=provider is not None,
            research_enabled=settings.research_enabled,
            research_withdrawal=research_engine is not None,
        )

    def client_key(request: Request) -> str:
        return request.client.host if request.client else "unknown"

    @router.get("/health")
    def health(db: Db) -> dict:
        db.scalar(select(1))
        return {"status": "ok", "instruments": len(registry())}

    @router.get("/ready")
    def ready(db: Db) -> dict:
        try:
            revisions = set(db.scalars(text("SELECT version_num FROM alembic_version")))
        except SQLAlchemyError as exc:
            raise HTTPException(503, "Database readiness check failed") from exc
        if revisions != {"0005"} or len(registry()) == 0:
            raise HTTPException(503, "Database migrations or instrument registry are incomplete")
        return {"status": "ready"}

    @router.get("/instruments")
    def instruments() -> list[InstrumentSummary]:
        return [instrument_summary(bank) for bank, _ in registry().values()]

    @router.get("/instruments/{name}/{version}")
    def questions(
        name: str,
        version: str,
        language: Literal["en", "ru", "kk"] = "en",
        pin: str | None = Query(None, pattern=r"^[a-f0-9]{64}$"),
    ) -> Questions:
        bank, digest = instrument_or_404(name, version)
        fields = instrument_summary(bank).model_dump()
        fields["language"] = language
        words = {item.id: item.wording for item in bank.items}
        overlay = None
        actual = None
        if language != "en":
            overlay, actual = adaptation_for(bank, digest, language)
            if pin and pin != actual:
                raise HTTPException(409, "Pinned adaptation is unavailable")
            words = overlay["items"]
        return Questions(
            **fields,
            facets=bank.facets,
            response_scale=overlay["response_scale"] if overlay else bank.response_scale,
            adaptation_sha256=actual,
            adaptation_status=overlay["status"] if overlay else "original",
            items=[Question(id=item.id, wording=words[item.id]) for item in bank.items],
        )

    @router.get("/research/instruments/{name}/{version}")
    def explore_instrument(name: str, version: str) -> dict:
        bank, digest = instrument_or_404(name, version)
        return {
            "instrument": bank.model_dump(),
            "sha256": digest,
            "adaptations": [
                adaptation_for(bank, digest, lang)[0]["adaptation_version"] for lang in ("ru", "kk")
            ],
            "calibration_status": "research artifacts only",
        }

    @router.get("/research/curves")
    def research_curves(
        kind: Artifact = "synthetic",
        domain: Domain = "O",
        item: str | None = Query(None, max_length=50),
        response: int = Query(3, ge=1, le=5),
    ) -> dict:
        return get_curves(kind, domain, item, response)

    @router.get("/research/benchmarks")
    def research_benchmarks() -> dict:
        return benchmarks()

    @router.post("/research/simulate")
    def research_simulate(body: SimulationRequest, request: Request) -> dict:
        limits.check("lab-simulate", client_key(request), 10, 60)
        return run_simulation(body)

    @router.get("/profile")
    def profile(request: Request, db: Db) -> AccountState:
        return account(current_owner(db, request, settings))

    @router.post("/session")
    def session(request: Request, response: Response, db: Db) -> AccountState:
        owner = current_owner(db, request, settings)
        if owner is None:
            limits.check("sessions", client_key(request), 40, 60)
            owner = Owner()
            db.add(owner)
            db.flush()
            issue(db, response, owner, settings)
        return account(owner)

    @router.post("/account", status_code=201)
    def register(body: Credentials, request: Request, response: Response, db: Db) -> AccountState:
        limits.check("credentials", client_key(request), 12, 60)
        owner = current_owner(db, request, settings, lock=True)
        if owner is None:
            if request.cookies.get(settings.cookie_name):
                raise HTTPException(401, "Guest session expired or has been replaced")
            owner = Owner()
        if owner.username:
            raise HTTPException(409, "This session already belongs to an account")
        owner.username, owner.password_hash = body.username, HASHER.hash(body.password)
        db.add(owner)
        revoke(db, request, settings)
        try:
            db.flush()
            issue(db, response, owner, settings)
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Username unavailable") from None
        return account(owner)

    @router.post("/session/login")
    def login(body: Credentials, request: Request, response: Response, db: Db) -> AccountState:
        limits.check("credentials", client_key(request), 12, 60)
        owner = db.scalar(select(Owner).where(Owner.username == body.username))
        if not verify_password(owner.password_hash if owner else None, body.password) or owner is None:
            raise HTTPException(401, "Invalid credentials")
        previous = current_owner(db, request, settings, lock=True)
        revoke(db, request, settings)
        if previous and previous.username is None:
            db.execute(update(Assessment).where(Assessment.owner_id == previous.id).values(owner_id=owner.id))
            db.delete(previous)
        issue(db, response, owner, settings)
        return account(owner)

    @router.delete("/session", status_code=204)
    def logout(request: Request, response: Response, db: Db) -> None:
        owner = current_owner(db, request, settings)
        if owner and owner.username is None:
            raise HTTPException(409, "Guest session can be removed using Delete private data")
        revoke(db, request, settings)
        db.commit()
        response.delete_cookie(
            settings.cookie_name, httponly=True, secure=settings.secure_cookie, samesite="strict"
        )

    @router.delete("/profile", status_code=204)
    def delete_profile(request: Request, response: Response, db: Db) -> None:
        owner = current_owner(db, request, settings, lock=True)
        if owner:
            db.execute(sql_delete(BudgetUsage).where(BudgetUsage.bucket == owner.id))
            db.delete(owner)
            db.commit()
        response.delete_cookie(
            settings.cookie_name, httponly=True, secure=settings.secure_cookie, samesite="strict"
        )

    @router.post("/assessments", status_code=201)
    def create(body: CreateAssessment, request: Request, db: Db) -> AssessmentSummary:
        owner = owner_required(db, request)
        bank, digest = instrument_or_404(body.instrument, body.version)
        adapted = adaptation_for(bank, digest, body.language)[1] if body.language != "en" else None
        limits.check("create", owner.id, 40, 60)
        record = db.get(Assessment, str(body.id))
        if record is None:
            record = Assessment(
                id=str(body.id),
                owner_id=owner.id,
                instrument=body.instrument,
                version=body.version,
                instrument_sha256=digest,
                language=body.language,
                adaptation_sha256=adapted,
            )
            db.add(record)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                record = db.get(Assessment, str(body.id))
                if record is None:
                    raise
        if (
            record.owner_id,
            record.instrument,
            record.version,
            record.language,
            record.adaptation_sha256,
        ) != (owner.id, body.instrument, body.version, body.language, adapted):
            raise HTTPException(409, "Assessment creation identifier unavailable")
        count = db.scalar(select(func.count()).select_from(Answer).where(Answer.assessment_id == record.id))
        return assessment_summary(record, count or 0)

    @router.get("/assessments")
    def history(request: Request, db: Db, offset: int = Query(0, ge=0, le=10000)) -> list[AssessmentSummary]:
        owner = current_owner(db, request, settings)
        if owner is None:
            return []
        count = select(func.count()).where(Answer.assessment_id == Assessment.id).scalar_subquery()
        rows = db.execute(
            select(Assessment, count)
            .where(Assessment.owner_id == owner.id)
            .order_by(Assessment.created_at.desc(), Assessment.id.desc())
            .offset(offset)
            .limit(50)
        )
        return [assessment_summary(record, answered) for record, answered in rows]

    @router.get("/assessments/{id}")
    def assessment(id: UUID, request: Request, db: Db) -> AssessmentState:
        record = own_assessment(db, request, id)
        answers = {key: row.value for key, row in answer_rows(db, record).items()}
        return AssessmentState(**assessment_summary(record, len(answers)).model_dump(), answers=answers)

    @router.put("/assessments/{id}/answers")
    def answers(id: UUID, body: WriteAnswers, request: Request, db: Db) -> AssessmentSummary:
        record = own_assessment(db, request, id, lock=True)
        if record.finalized_at:
            raise HTTPException(409, "Assessment has been finalized")
        try:
            validated_answers(bank_for(record), ((answer.item_id, answer.value) for answer in body.answers))
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from None
        stored = answer_rows(db, record)
        changes = [
            answer
            for answer in body.answers
            if answer.item_id not in stored
            or (stored[answer.item_id].value, stored[answer.item_id].elapsed_ms)
            != (answer.value, answer.elapsed_ms)
        ]
        if changes and body.revision != record.revision:
            raise HTTPException(409, "Assessment changed in another tab; reload to continue")
        for change in changes:
            existing = stored.get(change.item_id)
            if existing is None:
                existing = Answer(assessment_id=record.id, item_id=change.item_id)
                db.add(existing)
                stored[change.item_id] = existing
            existing.value, existing.elapsed_ms = change.value, change.elapsed_ms
        if changes:
            record.revision += 1
            db.commit()
        return assessment_summary(record, len(stored))

    @router.post("/assessments/{id}/finalize", response_model=AssessmentResult)
    def finalize(id: UUID, request: Request, db: Db) -> dict:
        record = own_assessment(db, request, id, lock=True)
        if record.result is not None:
            return result_payload(record)
        bank = bank_for(record)
        rows = answer_rows(db, record)
        values = {key: row.value for key, row in rows.items()}
        result = score(bank, values.items())
        if not result.complete:
            raise HTTPException(409, f"{result.total - result.answered} responses still required")
        timings = {key: row.elapsed_ms for key, row in rows.items() if row.elapsed_ms is not None}
        record.finalized_at = utcnow()
        distributions = {code: [0] * 5 for code in result.domains}
        for item in bank.items:
            distributions[item.domain][keyed(item, values[item.id]) - 1] += 1
        record.result = {
            **asdict(result),
            "domain_response_counts": distributions,
            "instrument_sha256": record.instrument_sha256,
            "finalized_at": record.finalized_at,
            "quality": describe_quality(bank, values, timings),
        }
        db.commit()
        return result_payload(record)

    @router.get("/assessments/{id}/result", response_model=AssessmentResult)
    def result(id: UUID, request: Request, db: Db) -> dict:
        return result_payload(own_assessment(db, request, id))

    @router.get("/assessments/{id}/export")
    def export(id: UUID, request: Request, db: Db) -> JSONResponse:
        record = own_assessment(db, request, id)
        answers = {key: row.value for key, row in sorted(answer_rows(db, record).items())}
        return JSONResponse(
            {
                "format": "persona-export-v1",
                "result": result_payload(record),
                "responses": answers,
                "questionnaire_language": record.language,
                "adaptation_sha256": record.adaptation_sha256,
            },
            headers={"Content-Disposition": 'attachment; filename="persona-report.json"'},
        )

    @router.get("/assessments/{id}/interpretation")
    def interpretation(id: UUID, request: Request, db: Db, locale: Locale = "en") -> dict:
        return translate_profile(build_interpretation(stored_result(own_assessment(db, request, id))), locale)

    @router.get("/assessments/{id}/pdf", responses={200: {"content": {"application/pdf": {}}}})
    def pdf(
        id: UUID,
        request: Request,
        db: Db,
        locale: Locale = "en",
        include_ai: bool = False,
        avatar: str | None = Query(None, pattern=r"^[a-z-]{1,30}$"),
    ) -> Response:
        record = own_assessment(db, request, id)
        saved = db.get(SavedNarrative, record.id) if include_ai else None
        return Response(
            report_pdf(
                bank_for(record),
                stored_result(record),
                locale,
                questionnaire=record.language,
                narrative=saved.payload if saved else None,
                avatar=avatar,
            ),
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="persona-report.pdf"'},
        )

    @router.delete("/assessments/{id}", status_code=204)
    def delete(id: UUID, request: Request, db: Db) -> None:
        record = own_assessment(db, request, id, lock=True)
        db.delete(record)
        db.commit()

    @router.get("/assessments/{id}/ai")
    def ai_read(id: UUID, request: Request, db: Db) -> dict | None:
        record = own_assessment(db, request, id)
        saved = db.get(SavedNarrative, record.id)
        return saved.payload if saved else None

    @router.delete("/assessments/{id}/ai", status_code=204)
    def ai_delete(id: UUID, request: Request, db: Db) -> None:
        record = own_assessment(db, request, id, lock=True)
        saved = db.get(SavedNarrative, record.id)
        if saved:
            db.delete(saved)
            db.commit()

    @router.post("/assessments/{id}/ai")
    def ai_generate(id: UUID, request: Request, body: AiRequest, db: Db) -> dict:
        record = own_assessment(db, request, id, lock=True)
        if not body.consent:
            raise HTTPException(403, "Consent required")
        if provider is None:
            raise HTTPException(503, "Interpretation unavailable")
        if (body.intent == "history") != (body.previous_id is not None):
            raise HTTPException(422, "Only historical interpretation requires a previous assessment")
        comparison = own_assessment(db, request, body.previous_id) if body.previous_id else None
        limits.check("ai-owner", record.owner_id, 5, 3600)
        limits.check("ai-global", "service", 45, 60)
        return generate_narrative(db, record, body, provider, comparison)

    @router.post("/assessments/{id}/research", status_code=204)
    def research_contribution(id: UUID, body: Consent, request: Request, db: Db) -> None:
        if research_engine is None or not settings.research_enabled:
            raise HTTPException(503, "Research intake is unavailable")
        if not body.consent:
            raise HTTPException(403, "Research consent required")
        record = own_assessment(db, request, id)
        stored_result(record)
        if record.language != "en":
            raise HTTPException(422, "Draft adaptation data is excluded from research intake")
        limits.check("research-contribution", record.owner_id, 10, 3600)
        responses = {key: row.value for key, row in answer_rows(db, record).items()}
        with Session(research_engine) as research_db:
            contribute(research_db, body, record, responses)

    @router.post("/research/withdraw", status_code=204)
    def research_withdrawal(body: Withdrawal, request: Request) -> None:
        if research_engine is None:
            raise HTTPException(503, "Research withdrawal is unavailable")
        limits.check("research-withdrawal", client_key(request), 30, 60)
        with Session(research_engine) as research_db:
            withdraw(research_db, body.token)

    app.include_router(router)
    return app


app = create_app()
