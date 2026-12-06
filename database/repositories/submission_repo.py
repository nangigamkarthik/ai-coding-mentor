from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models.submission import CodeSubmission
from database.repositories.base import BaseRepository


class CodeSubmissionRepository(BaseRepository[CodeSubmission]):
    """Async repository for CodeSubmission persistence."""

    def __init__(self, session: AsyncSession):
        super().__init__(CodeSubmission, session)

    async def get_by_review(self, review_id: str) -> Optional[CodeSubmission]:
        result = await self.session.execute(
            select(CodeSubmission).where(CodeSubmission.review_id == review_id)
        )
        return result.scalars().first()
