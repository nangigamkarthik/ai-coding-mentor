from ai.graph.workflow import build_review_graph
from ai.graph.nodes.aggregator import static_findings
from ai.agents.mentor.agent import make_hint
from ai.rag.ingestion.index import knowledge_documents
from apps.api.app.schemas.reviews import ReviewStatus, VerificationStatus
from apps.api.app.core.config import get_settings
from apps.api.app.schemas.auth import UserRegister
from apps.api.app.schemas.projects import ProjectCreate
from apps.api.app.schemas.reviews import ReviewCreate
from apps.api.app.services.auth_service import AuthService
from apps.api.app.services.project_service import ProjectService
from apps.api.app.services.review_service import ReviewService
from apps.api.app.worker import work_once
from database.models import Base, LearningProgress
from database.runtime import session_factory
from sqlalchemy import select
import pytest


def test_parallel_specialists_conflicts_and_partial_result():
    calls = []

    def quality(source, evidence):
        calls.append("quality")
        finding = next(
            f for f in static_findings(evidence) if f.source_rule == "AST-MUTABLE-DEFAULT"
        )
        draft = finding.model_copy(
            update={
                "detected_by": "QualityAgent",
                "severity": "LOW",
                "verification_status": VerificationStatus.UNCERTAIN,
            }
        )
        fake = draft.model_copy(
            update={"line_start": 999, "line_end": 999, "source_rule": "invented"}
        )
        return [draft, fake]

    def unavailable(source, evidence):
        calls.append("security")
        raise RuntimeError("mock service unavailable")

    graph = build_review_graph(agents={"quality": quality, "security": unavailable})
    state = graph.invoke(
        {
            "file_path": "demo.py",
            "source_code": "import sqlite3\ndef collect(items=[]):\n    return items\n",
        }
    )
    assert sorted(calls) == ["quality", "security"]
    assert state["status"] == ReviewStatus.PARTIAL
    assert state["conflicts"]
    assert sum(f.source_rule == "AST-MUTABLE-DEFAULT" for f in state["findings"]) == 1
    assert any(f.verification_status == VerificationStatus.REJECTED for f in state["findings"])
    assert state["scores"]["maintainability"] < 100


def test_mentor_returns_progressive_hints_and_curated_sources():
    state = build_review_graph().invoke(
        {"file_path": "sample.py", "source_code": "def f(items=[]):\n    return items"}
    )
    finding = next(f for f in state["findings"] if f.source_rule == "AST-MUTABLE-DEFAULT")
    hints = [make_hint(finding, i, "BEGINNER") for i in range(1, 5)]
    assert len({h.hint for h in hints}) == 4
    assert "sample.py:1" in hints[1].hint
    assert hints[0].references and knowledge_documents()
    assert make_hint(finding, 1, "EXPERT").hint != hints[0].hint


def test_durable_worker_isolated_accounts_and_learning(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "DATABASE_URL", "sqlite:///" + str(tmp_path / "reviews.sqlite"))
    monkeypatch.setattr(settings, "PERSISTENCE_ENABLED", True)
    session_factory.cache_clear()
    engine = session_factory().kw["bind"]
    try:
        Base.metadata.create_all(engine)
        auth = AuthService()
        owner = auth.register_user(
            UserRegister(email="owner@example.com", display_name="Owner", password="valid-password")
        )
        assert AuthService().get_user_by_id(owner.id).id == owner.id
        project = ProjectService().create_project(ProjectCreate(name="Worker test"), owner.id)
        service = ReviewService()
        review = service.create_review(
            ReviewCreate(project_id=project.id, source_code="import math\nprint(3)"), owner.id
        )
        assert review.status == ReviewStatus.QUEUED
        assert work_once()
        assert not work_once()
        assert service.get_review(review.id, owner.id).status == ReviewStatus.COMPLETED
        assert service.get_review_submission(review.id, owner.id).source_code.startswith(
            "import math"
        )
        assert service.get_review_findings(review.id, owner.id).findings
        with session_factory()() as session:
            assert session.scalar(select(LearningProgress)).review_count == 1
        assert not service.list_reviews(user_id="somebody-else").reviews
        from apps.api.app.core.errors import NotFoundError

        with pytest.raises(NotFoundError):
            service.get_review(review.id, "somebody-else")
    finally:
        engine.dispose()
        session_factory.cache_clear()
