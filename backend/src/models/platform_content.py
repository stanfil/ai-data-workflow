"""PlatformContent model for platform-adapted content."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional
from uuid import UUID, uuid4

from sqlalchemy import Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.database import Base

if TYPE_CHECKING:
    from .draft import Draft
    from .published_post import PublishedPost


class PlatformType(str, enum.Enum):
    """Supported social media platforms."""

    TWITTER = "twitter"
    YOUTUBE = "youtube"
    DOUYIN = "douyin"
    XIAOHONGSHU = "xiaohongshu"
    WECHAT = "wechat"


class PlatformContent(Base):
    """Platform-adapted content from a finalized draft."""

    __tablename__ = "platform_contents"

    __table_args__ = (
        UniqueConstraint("draft_id", "platform_type", name="uq_draft_platform"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    draft_id: Mapped[UUID] = mapped_column(
        ForeignKey("drafts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    platform_type: Mapped[PlatformType] = mapped_column(
        Enum(PlatformType, name="platformtype", native_enum=True, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )

    # AI-generated adapted content
    adapted_content: Mapped[str] = mapped_column(Text, nullable=False)

    # Platform-specific metadata
    # Twitter: {"hashtags": [...], "tweet_count": 8, "thread": [...]}
    # YouTube: {"timestamps": [...], "b_roll_suggestions": [...]}
    # 小红书: {"hashtags": [...], "emoji_count": 10}
    # 抖音: {"duration_seconds": 30, "hook": "...", "cta": "..."}
    # WeChat: {"sections": [...], "cover_image_prompt": "..."}
    platform_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    # User manual edits (overrides adapted_content when displaying)
    user_edits: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Approval status for publishing
    is_approved: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Compliance check result
    compliance_passed: Mapped[Optional[bool]] = mapped_column(nullable=True)
    compliance_issues: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    # Relationships
    draft: Mapped["Draft"] = relationship(back_populates="platform_contents")
    published_posts: Mapped[list["PublishedPost"]] = relationship(
        back_populates="platform_content",
        cascade="all, delete-orphan",
    )

    @property
    def final_content(self) -> str:
        """Get the final content (user edits if available, otherwise adapted)."""
        return self.user_edits if self.user_edits else self.adapted_content

    @property
    def character_count(self) -> int:
        """Get character count of final content."""
        return len(self.final_content)

    def approve(self) -> None:
        """Mark content as approved for publishing."""
        self.is_approved = True

    def unapprove(self) -> None:
        """Remove approval status."""
        self.is_approved = False

    def __repr__(self) -> str:
        return f"<PlatformContent(id={self.id}, platform={self.platform_type.value}, approved={self.is_approved})>"
