from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models.project import Project
from database.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, session: AsyncSession):
        super().__init__(Project, session)

    async def get_by_user(self, user_id: str) -> List[Project]:
        result = await self.session.execute(
            select(Project).where(Project.user_id == user_id)
        )
        return list(result.scalars().all())

    async def get_by_name(self, user_id: str, name: str) -> Optional[Project]:
        result = await self.session.execute(
            select(Project).where(Project.user_id == user_id, Project.name == name)
        )
        return result.scalars().first()
