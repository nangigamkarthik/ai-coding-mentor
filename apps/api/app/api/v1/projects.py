from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from apps.api.app.api.deps import get_review_user
from apps.api.app.schemas.auth import UserResponse
from apps.api.app.schemas.projects import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from apps.api.app.services.project_service import ProjectService, get_project_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new project",
)
def create_project(
    project_in: ProjectCreate,
    service: ProjectService = Depends(get_project_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ProjectResponse:
    return service.create_project(project_in, user_id=user.id if user else "user_default")


@router.get(
    "",
    response_model=ProjectListResponse,
    summary="List all projects",
)
def list_projects(
    user_id: Optional[str] = Query(None, description="Filter projects by user ID"),
    service: ProjectService = Depends(get_project_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ProjectListResponse:
    scope = user.id if user else "user_default"
    if user_id and user_id != scope:
        return ProjectListResponse(total=0, projects=[])
    return service.list_projects(user_id=scope)


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Get project by ID",
)
def get_project(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ProjectResponse:
    return service.get_project(project_id, user.id if user else "user_default")


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    summary="Update project by ID",
)
def update_project(
    project_id: str,
    project_update: ProjectUpdate,
    service: ProjectService = Depends(get_project_service),
    user: UserResponse | None = Depends(get_review_user),
) -> ProjectResponse:
    return service.update_project(project_id, project_update, user.id if user else "user_default")


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project by ID",
)
def delete_project(
    project_id: str,
    service: ProjectService = Depends(get_project_service),
    user: UserResponse | None = Depends(get_review_user),
) -> None:
    service.delete_project(project_id, user.id if user else "user_default")
