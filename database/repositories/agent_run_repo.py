from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models.agent_run import AgentRun
from database.repositories.base import BaseRepository


class AgentRunRepository(BaseRepository[AgentRun]):
    """Async repository for AgentRun telemetry persistence."""

    def __init__(self, session: AsyncSession):
        super().__init__(AgentRun, session)

    async def get_by_review(self, review_id: str) -> List[AgentRun]:
        result = await self.session.execute(
            select(AgentRun).where(AgentRun.review_id == review_id)
        )
        return list(result.scalars().all())
