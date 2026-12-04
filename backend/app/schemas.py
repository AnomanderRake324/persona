from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateAssessment(Input):
    id: UUID
    instrument: str = Field(max_length=40)
    version: str = Field(max_length=20)
    language: Literal["en", "ru", "kk"] = "en"


class Submission(Input):
    item_id: str = Field(min_length=1, max_length=48)
    value: Annotated[StrictInt, Field(ge=1, le=5)]
    elapsed_ms: Annotated[StrictInt, Field(ge=0, le=600000)] | None = None


class WriteAnswers(Input):
    revision: Annotated[StrictInt, Field(ge=0, le=2**31 - 1)]
    answers: list[Submission] = Field(min_length=1, max_length=300)


class Credentials(Input):
    username: str = Field(pattern=r"^[a-z][a-z0-9_.-]{2,31}$")
    password: str = Field(min_length=12, max_length=128)


class AssessmentSummary(BaseModel):
    language: str = "en"
    adaptation_sha256: str | None = None
    id: str
    instrument: str
    version: str
    created_at: str
    finalized_at: str | None
    total: int
    answered: int
    revision: int


class AssessmentState(AssessmentSummary):
    answers: dict[str, int]


class InstrumentSummary(BaseModel):
    instrument: str
    version: str
    name: str
    framework: str
    language: str
    total: int
    source: str
    license: str
    order: str


class Question(BaseModel):
    id: str
    wording: str


class Questions(InstrumentSummary):
    adaptation_sha256: str | None = None
    adaptation_status: str = "original"
    items: list[Question]
    response_scale: tuple[str, str, str, str, str]
    facets: dict[str, str]


class AccountState(BaseModel):
    username: str | None
    ai_enabled: bool
    research_enabled: bool
    research_withdrawal: bool


class ScaleResult(BaseModel):
    raw_score: int
    normalized_scale_score: float
    answered: int
    total: int
    raw_minimum: int
    raw_maximum: int


class QualityResult(BaseModel):
    version: str
    flags: list[str]
    answered: int
    missing: int
    longest_missing_run: int
    longest_same_option_run: int
    longest_alternating_run: int
    dominant_option_share: float
    timed_responses: int
    median_recorded_ms: float | None
    keyed_facet_disagreements: list[str]


class AssessmentResult(BaseModel):
    questionnaire_language: str = "en"
    adaptation_sha256: str | None = None
    instrument: str
    instrument_version: str
    instrument_sha256: str
    scoring_version: str
    missing_policy: str
    finalized_at: str
    answered: int
    total: int
    complete: bool
    domains: dict[str, ScaleResult]
    facets: dict[str, ScaleResult]
    standardized_scores: None
    population_percentiles: None
    measurement_uncertainty: None
    quality: QualityResult
    domain_response_counts: dict[str, list[int]] | None = None
