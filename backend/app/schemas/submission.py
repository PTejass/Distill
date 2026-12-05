from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.word_utils import count_words

REQUIRED_TEXT_COUNT = 10
MIN_WORDS_PER_TEXT = 150
MAX_WORDS_PER_TEXT = 250
MAX_CHARS_PER_TEXT = 10_000


class SubmissionIn(BaseModel):
    """Payload containing exactly 10 texts (150-250 words each)."""

    texts: list[str] = Field(
        ...,
        description="Exactly 10 text blocks, each between 150 and 250 words.",
        examples=[["word " * 160 for _ in range(10)]],
    )

    @field_validator("texts")
    @classmethod
    def validate_texts(cls, values: list[str]) -> list[str]:
        if len(values) != REQUIRED_TEXT_COUNT:
            raise ValueError(f"Expected exactly {REQUIRED_TEXT_COUNT} texts, got {len(values)}")

        for idx, text in enumerate(values, start=1):
            if len(text) > MAX_CHARS_PER_TEXT:
                raise ValueError(
                    f"Text {idx} exceeds maximum character limit of {MAX_CHARS_PER_TEXT}"
                )
            words = count_words(text)
            if words < MIN_WORDS_PER_TEXT or words > MAX_WORDS_PER_TEXT:
                raise ValueError(
                    f"Text {idx} has {words} words; must be between "
                    f"{MIN_WORDS_PER_TEXT} and {MAX_WORDS_PER_TEXT} words"
                )
        return values


class AnalysisOut(BaseModel):
    """AI-generated analysis capped at 100 words with title and genre."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str | None = None
    genre: str | None = None
    analysis_text: str
    word_count: int
    model_used: str
    created_at: datetime


class SubmissionItemOut(BaseModel):
    """Single submitted text item ordered by position (1..10)."""

    model_config = ConfigDict(from_attributes=True)

    position: int
    content: str
    word_count: int


class SubmissionOut(BaseModel):
    """Full submission detail with ordered items and AI analysis."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    analysis: AnalysisOut
    items: list[SubmissionItemOut]


class SubmissionSummaryOut(BaseModel):
    """Submission summary item returned in paginated history."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime
    analysis: AnalysisOut


class SubmissionListOut(BaseModel):
    """Paginated submission history response."""

    items: list[SubmissionSummaryOut]
    total: int
    limit: int
    offset: int


class GenreStatsOut(BaseModel):
    """Per-genre submission counts for the pentagonal stats chart."""

    counts: dict[str, int]
    total: int
