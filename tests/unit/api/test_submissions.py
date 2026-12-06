import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from apps.api.app.schemas.reviews import ReviewCreate
from apps.api.app.services.review_service import ReviewService
from database.models import Base
from database.repositories import CodeSubmissionRepository, ReviewRepository


@pytest.mark.asyncio
async def test_submit_code_and_retrieve_submission(api_client):
    code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    res = await api_client.post(
        "/api/v1/reviews",
        json={
            "source_code": code,
            "language": "Python",
            "file_path": "utils/math.py",
        },
    )
    assert res.status_code == 201
    review = res.json()
    assert review["language"] == "python"
    review_id = review["id"]

    sub_res = await api_client.get(f"/api/v1/reviews/{review_id}/submission")
    assert sub_res.status_code == 200
    sub = sub_res.json()
    assert sub["review_id"] == review_id
    assert sub["file_path"] == "utils/math.py"
    assert sub["line_count"] == 2
    assert sub["size_bytes"] == len(code.encode("utf-8"))
    assert len(sub["content_hash"]) == 64


@pytest.mark.asyncio
async def test_upload_python_file_success(api_client):
    py_content = b"def greet(name):\n    return f'Hello, {name}'\n"
    res = await api_client.post(
        "/api/v1/reviews/upload",
        files={"file": ("greeter.py", py_content, "text/x-python")},
    )
    assert res.status_code == 201
    review_id = res.json()["id"]

    sub_res = await api_client.get(f"/api/v1/reviews/{review_id}/submission")
    assert sub_res.status_code == 200
    assert sub_res.json()["file_path"] == "greeter.py"
    assert "def greet" in sub_res.json()["source_code"]


@pytest.mark.asyncio
async def test_upload_rejects_non_python_file(api_client):
    res = await api_client.post(
        "/api/v1/reviews/upload",
        files={"file": ("script.js", b"console.log(1);", "application/javascript")},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "INVALID_FILE_TYPE"


@pytest.mark.asyncio
async def test_rejects_path_traversal_and_unsupported_language(api_client):
    bad_path = await api_client.post(
        "/api/v1/reviews",
        json={"source_code": "x = 1", "file_path": "../../etc/passwd"},
    )
    assert bad_path.status_code == 422
    assert bad_path.json()["error"]["code"] == "VALIDATION_ERROR"

    bad_lang = await api_client.post(
        "/api/v1/reviews",
        json={"source_code": "fn main() {}", "language": "rust", "file_path": "main.rs"},
    )
    assert bad_lang.status_code == 422
    assert bad_lang.json()["error"]["code"] == "UNSUPPORTED_LANGUAGE"


@pytest.mark.asyncio
async def test_rejects_oversized_code(api_client):
    huge_code = "x = 1\n" * 25_000  # > 102,400 bytes
    res = await api_client.post(
        "/api/v1/reviews",
        json={"source_code": huge_code, "file_path": "huge.py"},
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "CODE_SIZE_EXCEEDED"


@pytest.mark.asyncio
async def test_persist_review_and_submission_to_db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        service = ReviewService()
        review_in = ReviewCreate(
            source_code="print('hello codementor')\n",
            language="python",
            file_path="hello.py",
        )
        created = await service.persist_review_to_db(session, review_in)
        await session.commit()

        review_repo = ReviewRepository(session)
        sub_repo = CodeSubmissionRepository(session)
        db_review = await review_repo.get(created.id)
        db_sub = await sub_repo.get_by_review(created.id)

        assert db_review is not None
        assert db_review.status == "QUEUED"
        assert db_sub is not None
        assert db_sub.file_path == "hello.py"
        assert "hello codementor" in db_sub.source_code

    await engine.dispose()
