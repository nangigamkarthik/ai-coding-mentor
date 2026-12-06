from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models.finding import Finding
from database.repositories.base import BaseRepository


class FindingRepository(BaseRepository[Finding]):
    def __init__(self, session: AsyncSession):
        super().__init__(Finding, session)

    async def get_by_review(self, review_id: str) -> List[Finding]:
        result = await self.session.execute(
            select(Finding).where(Finding.review_id == review_id)
        )
        return list(result.scalars().all())

    async def get_by_category(self, review_id: str, category: str) -> List[Finding]:
        result = await self.session.execute(
            select(Finding).where(
                Finding.review_id == review_id,
                Finding.category == category,
            )
        )
        return list(result.scalars().all())

    async def create_many(self, findings: List[Finding]) -> List[Finding]:
        self.session.add_all(findings)
        await self.session.flush()
        return findings
