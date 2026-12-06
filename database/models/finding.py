from typing import TYPE_CHECKING
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from database.models.review import Review


class Finding(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "findings"

    review_id: Mapped[str] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    confidence: Mapped[str] = mapped_column(String(20), nullable=False)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    line_start: Mapped[int] = mapped_column(Integer, nullable=False)
    line_end: Mapped[int] = mapped_column(Integer, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    impact: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    learning_concept: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    source_rule: Mapped[str] = mapped_column(String(100), nullable=False)
    detected_by: Mapped[str] = mapped_column(String(100), nullable=False)
    verified_by: Mapped[str] = mapped_column(String(100), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(20),
        default="CONFIRMED",
        nullable=False,
        index=True,
    )

    # Relationships
    review: Mapped["Review"] = relationship("Review", back_populates="findings")
