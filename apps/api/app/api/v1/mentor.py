from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from langchain_openai import OpenAIEmbeddings
from sqlalchemy import select

from ai.agents.mentor.agent import MentorHint, make_hint
from ai.rag.retrieval.retriever import QdrantRetriever
from apps.api.app.api.deps import get_review_user
from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import NotFoundError
from apps.api.app.schemas.auth import UserResponse
from apps.api.app.schemas.reviews import VerificationStatus
from apps.api.app.services.review_service import ReviewService, get_review_service
from database.models import LearningProgress
from database.runtime import session_factory

router = APIRouter(prefix="/mentor", tags=["Mentor"])


@lru_cache(maxsize=1)
def retriever() -> QdrantRetriever | None:
    settings = get_settings()
    if not settings.OPENAI_API_KEY:
        return None
    return QdrantRetriever(
        url=settings.QDRANT_URL,
        api_key=settings.QDRANT_API_KEY,
        embeddings=OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            api_key=settings.OPENAI_API_KEY,
            timeout=8,
            max_retries=1,
        ),
    )


@router.get("/progress")
def progress(
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> dict[str, int]:
    user_id = user.id if user else "guest_user"
    if get_settings().PERSISTENCE_ENABLED:
        with session_factory()() as session:
            return dict(
                session.execute(
                    select(LearningProgress.concept, LearningProgress.review_count).where(
                        LearningProgress.user_id == user_id,
                    )
                ).all()
            )
    return service.learning_counts(user_id)


@router.get("/{review_id}/{finding_id}")
def hint(
    review_id: str,
    finding_id: str,
    hint_level: Annotated[int, Query(ge=1, le=4)] = 1,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> MentorHint:
    user_id = user.id if user else "guest_user"
    findings = service.get_review_findings(review_id, user_id).findings
    for finding in findings:
        if finding.id == finding_id and finding.verification_status == VerificationStatus.CONFIRMED:
            skill = user.skill_level if user else "INTERMEDIATE"
            return make_hint(finding, hint_level, skill, retriever())
    raise NotFoundError(code="FINDING_NOT_FOUND", message="Confirmed finding does not exist.")
