from typing import TYPE_CHECKING
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.models.base import Base, TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from database.models.review import Review


class CodeSubmission(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "code_submissions"

    review_id: Mapped[str] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(50), default="python", nullable=False)
    file_path: Mapped[str] = mapped_column(String(255), default="main.py", nullable=False)

    # Relationships
    review: Mapped["Review"] = relationship("Review", back_populates="submission")
