from typing import Literal

from pydantic import BaseModel, Field


class PageLabel(BaseModel):

    source: str = Field(min_length=1, max_length=255)
    page: int = Field(ge=1)


class AnnotationRequest(BaseModel):

    question_id: str = Field(pattern=r"^Q\d{3}$")

    dataset_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    index_hash: str = Field(pattern=r"^[a-f0-9]{64}$")

    relevant_pages: list[PageLabel] = Field(
        max_length=200
    )

    notes: str = Field(
        min_length=10,
        max_length=2000
    )

    decision: Literal[
        "answerable",
        "out_of_scope",
        "draft"
    ]

    review_complete: bool = False


class BenchmarkRequest(BaseModel):

    top_k_values: list[
        Literal[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    ] = Field(
        default=[1, 3, 5, 10],
        min_length=1,
        max_length=10
    )

    repeats: int = Field(
        default=3,
        ge=1,
        le=5
    )

    dataset_hash: str
    index_hash: str


class AnswerAuditRequest(BaseModel):

    question_id: str = Field(pattern=r"^Q\d{3}$")

    top_k: int = Field(
        default=5,
        ge=1,
        le=10
    )

    synthetic_confirmed: Literal[True]

    dataset_hash: str
    index_hash: str


class ClaimReview(BaseModel):

    claim: str = Field(
        min_length=3,
        max_length=2000
    )

    label: Literal[
        "supported",
        "unsupported",
        "uncertain"
    ]

    source_id: str = Field(
        default="",
        max_length=20
    )

    evidence_quote: str = Field(
        default="",
        max_length=4000
    )


class GroundingReviewRequest(BaseModel):

    audit_id: str

    claims: list[ClaimReview] = Field(
        min_length=1,
        max_length=100
    )

    reviewed_all_factual_claims: Literal[True]
