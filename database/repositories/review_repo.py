from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from database.models.review import Review
from database.repositories.base import BaseRepository


class ReviewRepository(BaseRepository[Review]):
    def __init__(self, session: AsyncSession):
        super().__init__(Review, session)

    async def get_with_details(self, review_id: str) -> Optional[Review]:
        result = await self.session.execute(
            select(Review)
            .where(Review.id == review_id)
            .options(
                selectinload(Review.submission),
                selectinload(Review.findings),
                selectinload(Review.agent_runs),
            )
        )
        return result.scalars().first()

    async def get_by_project(self, project_id: str) -> List[Review]:
        result = await self.session.execute(
            select(Review).where(Review.project_id == project_id)
        )
        return list(result.scalars().all())

    async def update_status(self, review_id: str, status: str) -> Optional[Review]:
        review = await self.get(review_id)
        if review:
            review.status = status
            await self.session.flush()
            await self.session.refresh(review)
        return review
