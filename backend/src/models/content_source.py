"""Content source model for tracking RSS feeds, web pages, and social media sources."""

import uuid
from datetime import datetime
from typing import Literal

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ..db.database import Base

SourceType = Literal["rss_feed", "web_page", "twitter_keyword", "youtube_channel"]
SourceStatus = Literal["active", "paused", "error"]


class ContentSource(Base):
    """Content source for automated resource collection."""

    __tablename__ = "content_sources"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique source identifier",
    )

    # Foreign Key
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to user who owns this source",
    )

    # Source Configuration
    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of content source (rss_feed, web_page, twitter_keyword, youtube_channel)",
    )

    url_or_keyword: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="RSS feed URL, web page URL, Twitter keyword, or YouTube channel ID",
    )

    display_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Human-readable name for this source",
    )

    # Collection Settings
    fetch_frequency_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="60",
        comment="How often to fetch content (in minutes)",
    )

    max_items_per_fetch: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="50",
        comment="Maximum items to collect per fetch operation",
    )

    # Status Tracking
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="active",
        index=True,
        comment="Source status (active, paused, error)",
    )

    last_fetched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp of last successful fetch",
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Last error message if fetch failed",
    )

    error_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
        comment="Consecutive error count (resets on success)",
    )

    # Metadata
    fetch_config: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Source-specific configuration (selectors, filters, etc.)",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Source creation timestamp",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Last source update timestamp",
    )

    def __repr__(self) -> str:
        return (
            f"<ContentSource(id={self.id}, type={self.source_type}, "
            f"name={self.display_name}, status={self.status})>"
        )
