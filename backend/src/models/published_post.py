"""Published post model for tracking multi-platform publishing."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.database import Base

if TYPE_CHECKING:
    from .platform_content import PlatformContent


class PublishStatus(str, enum.Enum):
    """Status of a published post."""

    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PublishedPost(Base):
    """Model for tracking published posts across platforms."""

    __tablename__ = "published_posts"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    platform_content_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("platform_contents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Scheduling
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Status tracking
    status: Mapped[PublishStatus] = mapped_column(
        Enum(PublishStatus, name="publishstatus", native_enum=True, values_callable=lambda x: [e.value for e in x]),
        default=PublishStatus.SCHEDULED,
        nullable=False,
        index=True,
    )
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Platform response
    platform_post_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    platform_post_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    # Engagement metrics (collected after publishing)
    engagement_metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    metrics_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    platform_content: Mapped["PlatformContent"] = relationship(
        "PlatformContent",
        back_populates="published_posts",
    )

    def __repr__(self) -> str:
        """String representation."""
        return f"<PublishedPost {self.id} status={self.status.value}>"

    @property
    def is_due(self) -> bool:
        """Check if post is due for publishing."""
        if self.status != PublishStatus.SCHEDULED:
            return False
        if self.scheduled_at is None:
            return True
        return datetime.now(self.scheduled_at.tzinfo) >= self.scheduled_at

    @property
    def can_retry(self) -> bool:
        """Check if post can be retried."""
        return self.status == PublishStatus.FAILED and self.retry_count < self.max_retries

    def mark_publishing(self) -> None:
        """Mark post as currently being published."""
        self.status = PublishStatus.PUBLISHING

    def mark_published(self, post_id: str, post_url: str) -> None:
        """Mark post as successfully published."""
        self.status = PublishStatus.PUBLISHED
        self.published_at = datetime.now(self.created_at.tzinfo)
        self.platform_post_id = post_id
        self.platform_post_url = post_url
        self.last_error = None

    def mark_failed(self, error: str) -> None:
        """Mark post as failed with error."""
        self.status = PublishStatus.FAILED
        self.last_error = error
        self.retry_count += 1

    def cancel(self) -> None:
        """Cancel scheduled post."""
        if self.status == PublishStatus.SCHEDULED:
            self.status = PublishStatus.CANCELLED

    def update_metrics(self, metrics: dict) -> None:
        """Update engagement metrics."""
        self.engagement_metrics = metrics
        self.metrics_updated_at = datetime.now(self.created_at.tzinfo)
