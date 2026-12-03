from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import JSON, ForeignKey, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .ai import PROMPT_VERSION, AiRequest, Provider, ProviderError, scores_for
from .ai_budget import reserve_budget
from .database import Assessment, Base, new_id


class SavedNarrative(Base):
    __tablename__ = "ai_narratives"
    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("assessments.id", ondelete="CASCADE"), primary_key=True
    )
    job: Mapped[str | None] = mapped_column(String(36))
    reserved_until: Mapped[str | None] = mapped_column(String(32))
    payload: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))


def reserve(db: Session, record: Assessment) -> str:
    active = db.scalar(
        select(SavedNarrative).where(SavedNarrative.assessment_id == record.id).with_for_update()
    )
    now = datetime.now(UTC)
    if active is None:
        active = SavedNarrative(assessment_id=record.id)
        db.add(active)
    if active.reserved_until and active.reserved_until > now.isoformat():
        raise HTTPException(409, "A generation is already running")
    job = new_id()
    active.job = job
    active.reserved_until = (now + timedelta(minutes=2)).isoformat()
    db.commit()
    return job


def generate_narrative(
    db: Session,
    record: Assessment,
    body: AiRequest,
    provider: Provider,
    comparison: Assessment | None,
) -> dict:
    if record.result is None:
        raise HTTPException(409, "Submit this assessment before requesting interpretation")
    if comparison and (
        comparison.result is None
        or comparison.id == record.id
        or comparison.instrument != record.instrument
        or comparison.version != record.version
        or comparison.language != record.language
        or comparison.adaptation_sha256 != record.adaptation_sha256
        or comparison.instrument_sha256 != record.instrument_sha256
        or (comparison.finalized_at or "") > (record.finalized_at or "")
    ):
        raise HTTPException(
            422, "Historical reports must use an earlier result with the same instrument and version"
        )
    scores = scores_for(record.result, body.intent, body.focus)
    previous = (
        scores_for(comparison.result, body.intent, body.focus) if comparison and comparison.result else None
    )
    quote = getattr(provider, "reservation_microusd", None)
    try:
        charge = quote() if quote else 0
    except ProviderError as exc:
        raise HTTPException(503, "Provider spending limits are unavailable") from exc
    reserve_budget(db, record.owner_id, charge)
    job = reserve(db, record)
    generated = None
    try:
        generated = provider.generate(
            locale=body.locale, intent=body.intent, scores=scores, previous=previous
        )
        generated.narrative.verify(set(scores))
    except ProviderError:
        pass
    except ValueError:
        generated = None
    active = db.scalar(
        select(SavedNarrative)
        .where(
            SavedNarrative.assessment_id == record.id,
            SavedNarrative.job == job,
        )
        .with_for_update()
    )
    if active is None:
        raise HTTPException(409, "Generation was canceled")
    active.job = active.reserved_until = None
    if generated is None:
        db.commit()
        raise HTTPException(503, "Interpretation is temporarily unavailable")
    turns = list((active.payload or {}).get("turns", []))
    turns.append(
        {
            "intent": body.intent,
            "focus": body.focus,
            "locale": body.locale,
            **generated.narrative.model_dump(),
        }
    )
    active.payload = {
        "turns": turns[-5:],
        **generated.narrative.model_dump(),
        "usage": generated.usage.model_dump(),
        "model": generated.model,
        "estimated_usd": generated.estimated_usd,
        "prompt_version": PROMPT_VERSION,
        "locale": body.locale,
    }
    db.commit()
    return active.payload
