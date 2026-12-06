"""Idempotent development database seed script."""

import asyncio
from apps.api.app.core.security import hash_password
from database.models import Project, User
from database.repositories import ProjectRepository, UserRepository
from database.session import async_session_factory


async def seed_development_data() -> None:
    """Insert default developer user and sample project if they do not exist."""
    async with async_session_factory() as session:
        user_repo = UserRepository(session)
        project_repo = ProjectRepository(session)

        demo_email = "demo@codementor.ai"
        user = await user_repo.get_by_email(demo_email)
        if not user:
            user = User(
                email=demo_email,
                password_hash=hash_password("DemoPassword123!"),
                display_name="Demo Developer",
                skill_level="INTERMEDIATE",
            )
            await user_repo.create(user)

        existing_project = await project_repo.get_by_name(user.id, "Sample Python Service")
        if not existing_project:
            project = Project(
                user_id=user.id,
                name="Sample Python Service",
                description="Starter project for CodeMentor AI Python reviews",
                primary_language="python",
            )
            await project_repo.create(project)

        await session.commit()


if __name__ == "__main__":
    asyncio.run(seed_development_data())
