"""User preferences model for AI behavior and platform settings."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.database import Base

if TYPE_CHECKING:
    from .user import User


class UserPreferences(Base):
    """User-specific preferences for AI generation and publishing."""

    __tablename__ = "user_preferences"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique preference record identifier",
    )

    # Foreign Key
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
        comment="Reference to user",
    )

    # Content Preferences
    preferred_topics: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        server_default="{}",
        comment="Topics of interest for content curation (e.g., ['AI', 'Tech', 'Productivity'])",
    )

    tone_style: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        server_default="professional",
        comment="Preferred writing tone (e.g., 'professional', 'casual', 'humorous')",
    )

    target_audience: Mapped[str] = mapped_column(
        Text,
        nullable=True,
        comment="Description of target audience for content adaptation",
    )

    # AI Model Preferences
    preferred_draft_model: Mapped[str] = mapped_column(
        String(100),
        nullable=True,
        comment="Preferred LLM model for drafting (overrides default)",
    )

    max_tokens_per_draft: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="2000",
        comment="Maximum tokens for draft generation",
    )

    # Platform-Specific Settings
    platform_configs: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Platform-specific settings (character limits, hashtag preferences, etc.)",
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Preference creation timestamp",
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Last preference update timestamp",
    )

    # Relationships
    user: Mapped["User"] = relationship(
        "User",
        back_populates="preferences",
    )

    def __repr__(self) -> str:
        return (
            f"<UserPreferences(user_id={self.user_id}, "
            f"tone={self.tone_style}, topics={len(self.preferred_topics)})>"
        )
