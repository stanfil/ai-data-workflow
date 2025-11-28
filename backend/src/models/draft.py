"""Draft model for AI-generated content."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.database import Base

if TYPE_CHECKING:
    from .draft_resource import DraftResource
    from .platform_content import PlatformContent
    from .user import User


class DraftStatus(str, enum.Enum):
    """Draft status enumeration."""

    IN_PROGRESS = "in_progress"
    FINALIZED = "finalized"


class Draft(Base):
    """Draft model for AI-generated content with version history."""

    __tablename__ = "drafts"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    topic: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    angle: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    status: Mapped[DraftStatus] = mapped_column(
        Enum(DraftStatus),
        default=DraftStatus.IN_PROGRESS,
        nullable=False,
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Feedback loop tracking
    # Format: [{"version": 1, "feedback": "make it more technical", "timestamp": "..."}]
    feedback_history: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # AI-generated images (URLs)
    # Format: [{"url": "...", "prompt": "...", "caption": "..."}]
    generated_images: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # Word count tracking
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )
    finalized_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationships
    user: Mapped["User"] = relationship(back_populates="drafts")
    resource_associations: Mapped[list["DraftResource"]] = relationship(
        back_populates="draft",
        cascade="all, delete-orphan",
    )
    platform_contents: Mapped[list["PlatformContent"]] = relationship(
        back_populates="draft",
        cascade="all, delete-orphan",
    )

    @property
    def resources(self) -> list:
        """Get associated resources."""
        return [assoc.resource for assoc in self.resource_associations]

    def add_feedback(self, feedback: str) -> None:
        """Add feedback entry to history."""
        from datetime import datetime

        entry = {
            "version": self.version,
            "feedback": feedback,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self.feedback_history = [*self.feedback_history, entry]

    def finalize(self) -> None:
        """Mark draft as finalized."""
        self.status = DraftStatus.FINALIZED
        self.finalized_at = datetime.utcnow()

    def __repr__(self) -> str:
        return f"<Draft(id={self.id}, title='{self.title[:30]}...', status={self.status.value})>"
