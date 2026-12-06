import hashlib
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import NotFoundError, ValidationError
from apps.api.app.schemas.reviews import (
    CodeSubmissionResponse,
    FindingSchema,
    ReviewCreate,
    ReviewFindingsResponse,
    ReviewListResponse,
    ReviewResponse,
    ReviewStatus,
    ReviewStatusResponse,
    VerificationStatus,
)
from apps.api.app.services.review_runner import run_review
from database.models import CodeSubmission, Project, Review
from database.models.review import Review as ReviewModel
from database.models.submission import CodeSubmission as CodeSubmissionModel
from database.repositories import CodeSubmissionRepository, ReviewRepository
from database.review_jobs import owned_reviews, public_findings, review_response
from database.runtime import session_factory


class ReviewService:
    """Service implementation for code submissions, reviews, and findings."""

    def __init__(self) -> None:
        self._reviews: Dict[str, ReviewResponse] = {}
        self._submissions: Dict[str, CodeSubmissionResponse] = {}
        self._findings: Dict[str, List[FindingSchema]] = {}
        self._owners: dict[str, str] = {}
        self._learning: dict[str, Counter[str]] = defaultdict(Counter)

    def _validate_submission(self, review_in: ReviewCreate) -> tuple[int, int, str]:
        settings = get_settings()
        if review_in.language not in settings.SUPPORTED_LANGUAGES:
            raise ValidationError(
                code="UNSUPPORTED_LANGUAGE",
                message=f"Language '{review_in.language}' is not supported. Supported: {settings.SUPPORTED_LANGUAGES}",
                details={"language": review_in.language, "supported": settings.SUPPORTED_LANGUAGES},
            )

        encoded = review_in.source_code.encode("utf-8")
        size_bytes = len(encoded)
        if size_bytes > settings.MAX_CODE_SIZE_BYTES:
            raise ValidationError(
                code="CODE_SIZE_EXCEEDED",
                message=f"Submitted code size ({size_bytes} bytes) exceeds limit ({settings.MAX_CODE_SIZE_BYTES} bytes).",
                details={"size_bytes": size_bytes, "max_bytes": settings.MAX_CODE_SIZE_BYTES},
            )

        line_count = len(review_in.source_code.splitlines())
        content_hash = hashlib.sha256(encoded).hexdigest()
        return size_bytes, line_count, content_hash

    def create_review(self, review_in: ReviewCreate, user_id: str = "guest_user") -> ReviewResponse:
        size_bytes, line_count, content_hash = self._validate_submission(review_in)
        review_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)

        if get_settings().PERSISTENCE_ENABLED:
            with session_factory().begin() as session:
                if review_in.project_id:
                    project = session.get(Project, review_in.project_id, with_for_update=True)
                    if not project or project.user_id != user_id:
                        raise NotFoundError(code="PROJECT_NOT_FOUND", message="Project does not exist.")
                row = Review(
                    id=review_id, user_id=user_id, project_id=review_in.project_id,
                    language=review_in.language, status=ReviewStatus.QUEUED.value, created_at=now,
                    submission=CodeSubmission(
                        source_code=review_in.source_code, language=review_in.language,
                        file_path=review_in.file_path, created_at=now,
                    ),
                )
                session.add(row)
                session.flush()
                return review_response(row)

        review = ReviewResponse(
            id=review_id,
            project_id=review_in.project_id,
            status=ReviewStatus.QUEUED,
            language=review_in.language,
            overall_score=None,
            scores=None,
            findings_count=0,
            created_at=now,
            completed_at=None,
        )

        submission = CodeSubmissionResponse(
            review_id=review_id,
            file_path=review_in.file_path,
            language=review_in.language,
            source_code=review_in.source_code,
            line_count=line_count,
            size_bytes=size_bytes,
            content_hash=content_hash,
            created_at=now,
        )

        self._reviews[review_id] = review
        self._submissions[review_id] = submission
        self._findings[review_id] = []
        self._owners[review_id] = user_id
        return review

    def process_review(self, review_id: str) -> None:
        review = self._reviews[review_id]
        if review.status != ReviewStatus.QUEUED:
            return
        submission = self._submissions[review_id]

        def progress(status: ReviewStatus) -> None:
            self._reviews[review_id] = review.model_copy(update={"status": status})

        progress(ReviewStatus.STATIC_ANALYSIS)
        result = run_review(submission.source_code, submission.file_path, progress)
        findings = [
            finding for finding in result.get("findings", [])
            if finding.verification_status != VerificationStatus.REJECTED
        ]
        self._findings[review_id] = findings
        self._learning[self._owners[review_id]].update({
            finding.learning_concept for finding in findings
            if finding.verification_status == VerificationStatus.CONFIRMED
        })
        self._reviews[review_id] = review.model_copy(update={
            "status": result["status"], "completed_at": datetime.now(timezone.utc),
            "findings_count": len(findings), "scores": result.get("scores"),
            "overall_score": result.get("overall_score"),
            "conflicts": result.get("conflicts", []),
            "specialist_status": {agent["name"]: agent["status"] for agent in result.get("agent_results", [])},
        })

    async def persist_review_to_db(
        self,
        session: AsyncSession,
        review_in: ReviewCreate,
        user_id: Optional[str] = None,
    ) -> ReviewResponse:
        """Persist a new review and its CodeSubmission into the async database."""
        self._validate_submission(review_in)
        review_repo = ReviewRepository(session)
        submission_repo = CodeSubmissionRepository(session)

        review_model = ReviewModel(
            project_id=review_in.project_id,
            user_id=user_id,
            status=ReviewStatus.QUEUED.value,
            language=review_in.language,
        )
        await review_repo.create(review_model)

        submission_model = CodeSubmissionModel(
            review_id=review_model.id,
            source_code=review_in.source_code,
            language=review_in.language,
            file_path=review_in.file_path,
        )
        await submission_repo.create(submission_model)

        return ReviewResponse(
            id=review_model.id,
            project_id=review_model.project_id,
            status=ReviewStatus(review_model.status),
            language=review_model.language,
            overall_score=review_model.overall_score,
            scores=None,
            findings_count=0,
            created_at=review_model.created_at,
            completed_at=review_model.completed_at,
        )

    @staticmethod
    def _get_owned_row(session, review_id: str, user_id: str) -> Review:
        row = session.scalar(owned_reviews(user_id).where(Review.id == review_id))
        if not row:
            raise NotFoundError(code="REVIEW_NOT_FOUND", message=f"Review with ID '{review_id}' does not exist.")
        return row

    def get_review_submission(self, review_id: str, user_id: str = "guest_user") -> CodeSubmissionResponse:
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory()() as session:
                row = self._get_owned_row(session, review_id, user_id).submission
                if row is not None:
                    encoded = row.source_code.encode("utf-8")
                    return CodeSubmissionResponse(
                        review_id=review_id, file_path=row.file_path, language=row.language,
                        source_code=row.source_code, line_count=len(row.source_code.splitlines()),
                        size_bytes=len(encoded), content_hash=hashlib.sha256(encoded).hexdigest(),
                        created_at=row.created_at,
                    )
        else:
            self.get_review(review_id, user_id)
        submission = self._submissions.get(review_id)
        if not submission:
            raise NotFoundError(
                code="SUBMISSION_NOT_FOUND",
                message=f"Code submission for review '{review_id}' does not exist.",
                details={"review_id": review_id},
            )
        return submission

    def get_review(self, review_id: str, user_id: str = "guest_user") -> ReviewResponse:
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory()() as session:
                return review_response(self._get_owned_row(session, review_id, user_id))
        review = self._reviews.get(review_id)
        if not review or self._owners.get(review_id) != user_id:
            raise NotFoundError(
                code="REVIEW_NOT_FOUND",
                message=f"Review with ID '{review_id}' does not exist.",
                details={"review_id": review_id},
            )
        return review

    def get_review_status(self, review_id: str, user_id: str = "guest_user") -> ReviewStatusResponse:
        review = self.get_review(review_id, user_id)
        progress = 0
        current_step = "Queued for analysis"

        if review.status == ReviewStatus.QUEUED:
            progress = 10
            current_step = "Queued in analysis pipeline"
        elif review.status == ReviewStatus.PARSING:
            progress = 25
            current_step = "Parsing source code & generating AST"
        elif review.status == ReviewStatus.STATIC_ANALYSIS:
            progress = 40
            current_step = "Executing Ruff and Bandit static scanners"
        elif review.status == ReviewStatus.ROUTING:
            progress = 55
            current_step = "Routing evidence to specialist agents"
        elif review.status == ReviewStatus.RUNNING_AGENTS:
            progress = 70
            current_step = "Specialist agents analyzing evidence"
        elif review.status == ReviewStatus.AGGREGATING:
            progress = 80
            current_step = "Aggregating findings & checking conflicts"
        elif review.status == ReviewStatus.VERIFYING:
            progress = 90
            current_step = "Verifying claims against deterministic evidence"
        elif review.status == ReviewStatus.COMPLETED:
            progress = 100
            current_step = "Review completed"
        elif review.status == ReviewStatus.PARTIAL:
            progress = 100
            current_step = "Review completed with limited evidence"
        elif review.status == ReviewStatus.FAILED:
            progress = 100
            current_step = "Review failed"

        return ReviewStatusResponse(
            id=review.id,
            status=review.status,
            current_step=current_step,
            progress_percent=progress,
            created_at=review.created_at,
            completed_at=review.completed_at,
        )

    def get_review_findings(self, review_id: str, user_id: str = "guest_user") -> ReviewFindingsResponse:
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory()() as session:
                findings = public_findings(self._get_owned_row(session, review_id, user_id))
        else:
            self.get_review(review_id, user_id)
            findings = self._findings.get(review_id, [])
        return ReviewFindingsResponse(
            review_id=review_id,
            total_findings=len(findings),
            findings=findings,
        )

    def list_reviews(self, project_id: Optional[str] = None, user_id: str = "guest_user") -> ReviewListResponse:
        if get_settings().PERSISTENCE_ENABLED:
            query = owned_reviews(user_id).order_by(Review.created_at.desc())
            if project_id:
                query = query.where(Review.project_id == project_id)
            with session_factory()() as session:
                reviews = [review_response(row) for row in session.scalars(query)]
            return ReviewListResponse(total=len(reviews), reviews=reviews)
        reviews = [item for item in self._reviews.copy().values() if self._owners.get(item.id) == user_id]
        if project_id:
            reviews = [r for r in reviews if r.project_id == project_id]
        return ReviewListResponse(total=len(reviews), reviews=reviews)

    def learning_counts(self, user_id: str) -> dict[str, int]:
        return dict(self._learning.get(user_id, {}))


# Global singleton instance for in-memory service
_review_service = ReviewService()


def get_review_service() -> ReviewService:
    return _review_service
