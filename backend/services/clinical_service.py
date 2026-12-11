from backend.generator import generate_answer
from backend.schemas import AnswerResponse
from backend.db import save_query


def process_question(
    question: str,
    top_k: int = 5,
    owner_user_id: int | None = None
) -> dict:
    """Reuse the existing RAG generator and store its response."""

    raw_result = generate_answer(
        question,
        top_k
    )

    validated = AnswerResponse.model_validate(
        raw_result
    )

    result = validated.model_dump()

    result["query_id"] = save_query(
        result,
        owner_user_id=owner_user_id
    )

    return result
