import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from database.models import Base, CodeSubmission, Finding, Project, Review, User
from database.repositories import FindingRepository, ProjectRepository, ReviewRepository


@pytest.fixture
async def async_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.mark.asyncio
async def test_project_repository(async_session: AsyncSession):
    # Setup user
    user = User(
        email="test@codementor.io",
        password_hash="hash",
        display_name="Tester",
    )
    async_session.add(user)
    await async_session.flush()

    repo = ProjectRepository(async_session)

    # 1. Create
    p1 = Project(user_id=user.id, name="Project Alpha", primary_language="python")
    p2 = Project(user_id=user.id, name="Project Beta", primary_language="python")
    await repo.create(p1)
    await repo.create(p2)

    # 2. Get
    fetched = await repo.get(p1.id)
    assert fetched is not None
    assert fetched.name == "Project Alpha"

    # 3. List by user
    user_projects = await repo.get_by_user(user.id)
    assert len(user_projects) == 2

    # 4. Get by name
    beta = await repo.get_by_name(user.id, "Project Beta")
    assert beta is not None
    assert beta.id == p2.id

    # 5. Delete
    deleted = await repo.delete(p1.id)
    assert deleted is True
    assert await repo.get(p1.id) is None


@pytest.mark.asyncio
async def test_review_and_finding_repositories(async_session: AsyncSession):
    # Setup review
    review = Review(
        status="QUEUED",
        language="python",
    )
    async_session.add(review)
    await async_session.flush()

    submission = CodeSubmission(
        review_id=review.id,
        source_code="import os\n",
        language="python",
        file_path="main.py",
    )
    async_session.add(submission)
    await async_session.flush()

    # Repositories
    review_repo = ReviewRepository(async_session)
    finding_repo = FindingRepository(async_session)

    # Add Findings
    f1 = Finding(
        review_id=review.id,
        category="QUALITY",
        title="Unused import 'os'",
        severity="INFO",
        confidence="HIGH",
        file_path="main.py",
        line_start=1,
        line_end=1,
        evidence="import os",
        description="The imported module 'os' is never used.",
        impact="Adds unnecessary overhead and clutter.",
        recommendation="Remove unused import statement.",
        learning_concept="Clean Imports",
        source_rule="Ruff: F401",
        detected_by="QualityAgent",
    )
    f2 = Finding(
        review_id=review.id,
        category="SECURITY",
        title="Hardcoded API Key",
        severity="HIGH",
        confidence="HIGH",
        file_path="main.py",
        line_start=2,
        line_end=2,
        evidence="API_KEY = '12345'",
        description="Secret detected in source.",
        impact="Credential exposure risk.",
        recommendation="Store secret in environment variables.",
        learning_concept="Secrets Management",
        source_rule="Bandit: B105",
        detected_by="SecurityAgent",
    )
    await finding_repo.create_many([f1, f2])

    # 1. Update review status
    updated_review = await review_repo.update_status(review.id, "COMPLETED")
    assert updated_review is not None
    assert updated_review.status == "COMPLETED"

    # 2. Get review with details
    detailed_review = await review_repo.get_with_details(review.id)
    assert detailed_review is not None
    assert detailed_review.submission is not None
    assert detailed_review.submission.source_code == "import os\n"
    assert len(detailed_review.findings) == 2

    # 3. Filter findings by category
    security_findings = await finding_repo.get_by_category(review.id, "SECURITY")
    assert len(security_findings) == 1
    assert security_findings[0].title == "Hardcoded API Key"
