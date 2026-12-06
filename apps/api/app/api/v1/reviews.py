from pathlib import PurePosixPath
from typing import Optional
from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile, status
from pydantic import ValidationError as SchemaValidationError
from starlette.concurrency import run_in_threadpool

from apps.api.app.api.deps import get_review_user
from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import ValidationError
from apps.api.app.schemas.auth import UserResponse
from apps.api.app.schemas.reviews import (
    CodeSubmissionResponse,
    ReviewCreate,
    ReviewFindingsResponse,
    ReviewListResponse,
    ReviewResponse,
    ReviewStatusResponse,
)
from apps.api.app.services.review_service import ReviewService, get_review_service
from apps.api.app.services.project_service import get_project_service

router = APIRouter(prefix="/reviews", tags=["Reviews"])


def enqueue_review(review_in, service, user, tasks) -> ReviewResponse:
    if review_in.project_id and not get_settings().PERSISTENCE_ENABLED:
        get_project_service().get_project(review_in.project_id, user.id if user else "user_default")
    review = service.create_review(review_in, user.id if user else "guest_user")
    settings = get_settings()
    if settings.REVIEW_PROCESSING_ENABLED and not settings.PERSISTENCE_ENABLED:
        tasks.add_task(service.process_review, review.id)
    return review


@router.post(
    "",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit code for review",
)
def create_review(
    review_in: ReviewCreate,
    tasks: BackgroundTasks,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewResponse:
    return enqueue_review(review_in, service, user, tasks)


@router.post(
    "/upload",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a Python source file for review",
)
async def upload_review_file(
    tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Python (.py) source file"),
    project_id: Optional[str] = Form(None, description="Optional project ID"),
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewResponse:
    filename = (file.filename or "").strip()
    if not filename.lower().endswith(".py"):
        raise ValidationError(
            code="INVALID_FILE_TYPE",
            message="Only Python (.py) files are supported for upload in the MVP.",
            details={"filename": filename},
        )

    settings = get_settings()
    raw_bytes = await file.read(settings.MAX_CODE_SIZE_BYTES + 1)
    if len(raw_bytes) > settings.MAX_CODE_SIZE_BYTES:
        raise ValidationError(
            code="CODE_SIZE_EXCEEDED",
            message=f"Uploaded file exceeds maximum allowed size of {settings.MAX_CODE_SIZE_BYTES} bytes.",
            details={"max_bytes": settings.MAX_CODE_SIZE_BYTES},
        )

    try:
        source_code = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise ValidationError(
            code="INVALID_FILE_ENCODING",
            message="Uploaded file must be valid UTF-8 encoded text.",
            details={"filename": filename},
        )

    safe_name = PurePosixPath(filename.replace("\\", "/")).name or "main.py"
    try:
        review_in = ReviewCreate(
            project_id=project_id, source_code=source_code, language="python", file_path=safe_name,
        )
    except SchemaValidationError as error:
        raise ValidationError(code="VALIDATION_ERROR", message="Invalid Python upload.") from error
    return await run_in_threadpool(enqueue_review, review_in, service, user, tasks)


@router.get(
    "",
    response_model=ReviewListResponse,
    summary="List reviews",
)
def list_reviews(
    project_id: Optional[str] = Query(None, description="Filter reviews by project ID"),
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewListResponse:
    return service.list_reviews(project_id, user.id if user else "guest_user")


@router.get(
    "/{review_id}",
    response_model=ReviewResponse,
    summary="Get review details by ID",
)
def get_review(
    review_id: str,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewResponse:
    return service.get_review(review_id, user.id if user else "guest_user")


@router.get(
    "/{review_id}/status",
    response_model=ReviewStatusResponse,
    summary="Get review execution status and progress",
)
def get_review_status(
    review_id: str,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewStatusResponse:
    return service.get_review_status(review_id, user.id if user else "guest_user")


@router.get(
    "/{review_id}/findings",
    response_model=ReviewFindingsResponse,
    summary="Get confirmed findings and suggestions that need review",
)
def get_review_findings(
    review_id: str,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ReviewFindingsResponse:
    return service.get_review_findings(review_id, user.id if user else "guest_user")


@router.get(
    "/{review_id}/submission",
    response_model=CodeSubmissionResponse,
    summary="Get submitted source code and metadata for a review",
)
def get_review_submission(
    review_id: str,
    service: ReviewService = Depends(get_review_service),
    user: UserResponse | None = Depends(get_review_user),
) -> CodeSubmissionResponse:
    return service.get_review_submission(review_id, user.id if user else "guest_user")
