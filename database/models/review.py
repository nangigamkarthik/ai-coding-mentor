from datetime import datetime
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from database.models.project import Project
    from database.models.repository import Repository
    from database.models.user import User
    from database.models.submission import CodeSubmission
    from database.models.finding import Finding
    from database.models.agent_run import AgentRun


class Review(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "reviews"

    project_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    repository_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("repositories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    status: Mapped[str] = mapped_column(String(50), default="QUEUED", nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(50), default="python", nullable=False)
    commit_sha: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)

    # Scores
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    diagnostics: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    score_correctness: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_security: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_maintainability: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    score_testing: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Execution Timestamps
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="reviews")
    repository: Mapped[Optional["Repository"]] = relationship("Repository", back_populates="reviews")
    user: Mapped[Optional["User"]] = relationship("User", back_populates="reviews")
    submission: Mapped[Optional["CodeSubmission"]] = relationship(
        "CodeSubmission",
        back_populates="review",
        uselist=False,
        cascade="all, delete-orphan",
    )
    findings: Mapped[List["Finding"]] = relationship(
        "Finding",
        back_populates="review",
        cascade="all, delete-orphan",
    )
    agent_runs: Mapped[List["AgentRun"]] = relationship(
        "AgentRun",
        back_populates="review",
        cascade="all, delete-orphan",
    )
