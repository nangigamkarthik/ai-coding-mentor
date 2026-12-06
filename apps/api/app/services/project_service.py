import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional
from sqlalchemy import select

from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import NotFoundError
from apps.api.app.schemas.projects import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from database.models import Project
from database.runtime import session_factory


class ProjectService:
    """In-memory service implementation for projects (foundation for Phase 2/3)."""

    def __init__(self) -> None:
        self._projects: Dict[str, ProjectResponse] = {}

    def create_project(self, project_in: ProjectCreate, user_id: str = "user_default") -> ProjectResponse:
        project_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        project = ProjectResponse(
            id=project_id,
            user_id=user_id,
            name=project_in.name,
            description=project_in.description,
            primary_language=project_in.primary_language,
            created_at=now,
            updated_at=now,
        )
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory().begin() as session:
                session.add(Project(**project.model_dump()))
        else:
            self._projects[project_id] = project
        return project

    def get_project(self, project_id: str, user_id: str | None = None) -> ProjectResponse:
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory()() as session:
                row = session.get(Project, project_id)
                project = ProjectResponse.model_validate(row, from_attributes=True) if row else None
        else:
            project = self._projects.get(project_id)
        if not project or (user_id is not None and project.user_id != user_id):
            raise NotFoundError(
                code="PROJECT_NOT_FOUND",
                message=f"Project with ID '{project_id}' does not exist.",
                details={"project_id": project_id},
            )
        return project

    def list_projects(self, user_id: Optional[str] = None) -> ProjectListResponse:
        if get_settings().PERSISTENCE_ENABLED:
            query = select(Project).order_by(Project.created_at.desc())
            if user_id:
                query = query.where(Project.user_id == user_id)
            with session_factory()() as session:
                projects = [ProjectResponse.model_validate(row, from_attributes=True) for row in session.scalars(query)]
            return ProjectListResponse(total=len(projects), projects=projects)
        projects = list(self._projects.values())
        if user_id:
            projects = [p for p in projects if p.user_id == user_id]
        return ProjectListResponse(total=len(projects), projects=projects)

    def update_project(self, project_id: str, update_in: ProjectUpdate, user_id: str | None = None) -> ProjectResponse:
        project = self.get_project(project_id, user_id)
        updates = update_in.model_dump(exclude_none=True)
        updates["updated_at"] = datetime.now(timezone.utc)
        updated_project = project.model_copy(update=updates)
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory().begin() as session:
                row = session.get(Project, project_id, with_for_update=True)
                if row is None:
                    raise NotFoundError(code="PROJECT_NOT_FOUND", message="Project no longer exists.")
                for field, value in updates.items():
                    setattr(row, field, value)
                updated_project = ProjectResponse.model_validate(row, from_attributes=True)
        else:
            self._projects[project_id] = updated_project
        return updated_project

    def delete_project(self, project_id: str, user_id: str | None = None) -> bool:
        self.get_project(project_id, user_id)
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory().begin() as session:
                row = session.get(Project, project_id)
                if row:
                    session.delete(row)
        else:
            self._projects.pop(project_id, None)
        return True


# Global singleton instance for in-memory service
_project_service = ProjectService()


def get_project_service() -> ProjectService:
    return _project_service
