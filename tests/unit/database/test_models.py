import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from database.models import (
    AgentRun,
    Base,
    CodeSubmission,
    Conversation,
    Finding,
    LearningProgress,
    Message,
    Project,
    Repository,
    Review,
    User,
)


@pytest.fixture
async def async_db_session():
    # In-memory async SQLite engine for isolated unit testing
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_create_user_and_project_hierarchy(async_db_session: AsyncSession):
    # 1. Create User
    user = User(
        email="developer@example.com",
        password_hash="argon2_hashed_secret",
        display_name="Ada Lovelace",
        skill_level="EXPERT",
    )
    async_db_session.add(user)
    await async_db_session.flush()
    assert user.id is not None
    assert user.email == "developer@example.com"
    assert user.created_at is not None

    # 2. Create Project
    project = Project(
        user_id=user.id,
        name="Security Gateway",
        description="Zero-trust authentication gateway",
        primary_language="python",
    )
    async_db_session.add(project)
    await async_db_session.flush()
    assert project.id is not None
    assert project.user_id == user.id

    # 3. Create Repository
    repo = Repository(
        project_id=project.id,
        name="security-gateway",
        full_name="org/security-gateway",
        default_branch="main",
    )
    async_db_session.add(repo)
    await async_db_session.flush()
    assert repo.id is not None

    # 4. Create Review
    review = Review(
        project_id=project.id,
        repository_id=repo.id,
        user_id=user.id,
        status="RUNNING_AGENTS",
        language="python",
    )
    async_db_session.add(review)
    await async_db_session.flush()
    assert review.id is not None

    # 5. Create CodeSubmission
    submission = CodeSubmission(
        review_id=review.id,
        source_code="def execute(query):\n    db.raw(query)\n",
        language="python",
        file_path="gateway.py",
    )
    async_db_session.add(submission)
    await async_db_session.flush()
    assert submission.review_id == review.id

    # 6. Create Finding
    finding = Finding(
        review_id=review.id,
        category="SECURITY",
        title="SQL Injection via Raw Query",
        severity="CRITICAL",
        confidence="HIGH",
        file_path="gateway.py",
        line_start=2,
        line_end=2,
        evidence="db.raw(query)",
        description="Direct raw query execution leads to injection vulnerability.",
        impact="Critical risk of arbitrary data exfiltration.",
        recommendation="Use parameterized queries with SQLAlchemy text().",
        learning_concept="SQL Injection Prevention",
        source_rule="Bandit: B608",
        detected_by="SecurityAgent",
        verification_status="CONFIRMED",
    )
    async_db_session.add(finding)
    await async_db_session.flush()
    assert finding.id is not None
    assert finding.category == "SECURITY"

    # 7. Create AgentRun
    agent_run = AgentRun(
        review_id=review.id,
        agent_type="SECURITY",
        status="SUCCESS",
        latency_ms=1240.5,
        token_usage=850,
        model="claude-3-5-sonnet",
    )
    async_db_session.add(agent_run)
    await async_db_session.flush()
    assert agent_run.id is not None

    # 8. Create LearningProgress
    progress = LearningProgress(
        user_id=user.id,
        concept="SQL Injection Prevention",
        proficiency_score=0.75,
        review_count=3,
    )
    async_db_session.add(progress)
    await async_db_session.flush()
    assert progress.proficiency_score == 0.75
