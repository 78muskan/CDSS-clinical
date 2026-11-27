from typing import Literal

from pydantic import BaseModel, Field, field_validator


class QuestionRequest(BaseModel):
    """Validated clinical research question."""

    question: str = Field(
        min_length=3,
        max_length=2000
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10
    )

    synthetic_or_deidentified: Literal[True]

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        value = value.strip()

        if len(value) < 3:
            raise ValueError("Question is too short")

        return value


class EvidenceSource(BaseModel):
    """Evidence returned by the existing retrieval engine."""

    id: str | None = None
    chunk_id: int | None = None

    source: str

    page: int = Field(ge=1)

    text: str

    similarity: float = Field(ge=-1, le=1)


class AnswerResponse(BaseModel):
    """Validated RAG response with evidence."""

    query_id: int | None = None

    question: str
    answer: str

    sources: list[EvidenceSource]

    model: str
    status: str

    latency: float = Field(ge=0)

    retrieval_latency: float | None = Field(
        default=None,
        ge=0
    )

    generation_latency: float | None = Field(
        default=None,
        ge=0
    )

    disclaimer: str | None = None


class FeedbackRequest(BaseModel):
    query_id: int = Field(gt=0)

    feedback: Literal[
        "helpful",
        "not_helpful"
    ]
