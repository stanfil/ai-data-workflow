"""Resource model for collected content with embeddings and AI-generated metadata."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Literal

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from ..db.database import Base

if TYPE_CHECKING:
    from .draft_resource import DraftResource

ResourceStatus = Literal["new", "curated", "selected", "rejected", "archived"]


class Resource(Base):
    """Collected content resource with AI-powered metadata."""

    __tablename__ = "resources"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique resource identifier",
    )

    # Foreign Keys
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("content_sources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to content source",
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to user who owns this resource",
    )

    # Content Metadata
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="Resource title",
    )

    url: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True,
        comment="Original URL of the content",
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Full text content or description",
    )

    author: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Content author/creator",
    )

    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        comment="Original publication date",
    )

    # AI-Generated Metadata
    embedding: Mapped[Vector] = mapped_column(
        Vector(1536),
        nullable=True,
        comment="OpenAI ada-002 embedding for semantic similarity (1536 dimensions)",
    )

    ai_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="AI-generated 2-3 sentence summary",
    )

    relevance_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        index=True,
        comment="AI-generated relevance score (0-100)",
    )

    topic_tags: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        nullable=False,
        server_default="{}",
        comment="AI-extracted topic tags",
    )

    # Status and Workflow
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="new",
        index=True,
        comment="Curation status (new, curated, selected, rejected, archived)",
    )

    is_duplicate: Mapped[bool] = mapped_column(
        nullable=False,
        server_default="false",
        index=True,
        comment="Whether this resource is a near-duplicate of another",
    )

    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("resources.id", ondelete="SET NULL"),
        nullable=True,
        comment="Reference to original resource if this is a duplicate",
    )

    similarity_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        comment="Cosine similarity score with duplicate_of_id (if duplicate)",
    )

    # Additional Metadata
    raw_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        server_default="{}",
        comment="Raw metadata from source (images, links, etc.)",
    )

    # Timestamps
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="When resource was collected",
    )

    curated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When AI curation was completed",
    )

    # Relationships
    draft_associations: Mapped[list["DraftResource"]] = relationship(
        back_populates="resource",
        cascade="all, delete-orphan",
    )

    # Indexes for efficient queries
    __table_args__ = (
        # Index for semantic search with pgvector
        Index(
            "idx_resources_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Composite index for user resource queries
        Index("idx_resources_user_status", "user_id", "status", "collected_at"),
        # Index for duplicate detection
        Index("idx_resources_duplicates", "user_id", "is_duplicate"),
    )

    def __repr__(self) -> str:
        return (
            f"<Resource(id={self.id}, title={self.title[:50]}, "
            f"status={self.status}, score={self.relevance_score})>"
        )
