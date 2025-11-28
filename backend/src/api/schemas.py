"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


# ============================================================================
# Content Source Schemas
# ============================================================================


class ContentSourceCreate(BaseModel):
    """Schema for creating a new content source."""

    source_type: Literal["rss_feed", "web_page", "twitter_keyword", "youtube_channel"] = Field(
        ...,
        description="Type of content source",
    )
    url_or_keyword: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="RSS feed URL, web page URL, Twitter keyword, or YouTube channel ID",
    )
    display_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Human-readable name for this source",
    )
    fetch_frequency_minutes: int = Field(
        default=60,
        ge=5,
        le=1440,
        description="How often to fetch content (5-1440 minutes)",
    )
    max_items_per_fetch: int = Field(
        default=50,
        ge=1,
        le=200,
        description="Maximum items to collect per fetch (1-200)",
    )
    fetch_config: dict = Field(
        default_factory=dict,
        description="Source-specific configuration",
    )


class ContentSourceUpdate(BaseModel):
    """Schema for updating a content source."""

    display_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    fetch_frequency_minutes: int | None = Field(
        default=None,
        ge=5,
        le=1440,
    )
    max_items_per_fetch: int | None = Field(
        default=None,
        ge=1,
        le=200,
    )
    status: Literal["active", "paused", "error"] | None = None
    fetch_config: dict | None = None


class ContentSourceResponse(BaseModel):
    """Schema for content source response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    source_type: str
    url_or_keyword: str
    display_name: str
    fetch_frequency_minutes: int
    max_items_per_fetch: int
    status: str
    last_fetched_at: datetime | None
    last_error: str | None
    error_count: int
    fetch_config: dict
    created_at: datetime
    updated_at: datetime


# ============================================================================
# Resource Schemas
# ============================================================================


class ResourceResponse(BaseModel):
    """Schema for resource response."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    user_id: UUID
    title: str
    url: str
    content: str
    author: str | None
    published_at: datetime | None
    ai_summary: str | None
    relevance_score: float | None
    topic_tags: list[str]
    status: str
    is_duplicate: bool
    duplicate_of_id: UUID | None
    similarity_score: float | None
    raw_metadata: dict
    collected_at: datetime
    curated_at: datetime | None


class ResourceListResponse(BaseModel):
    """Schema for paginated resource list."""

    resources: list[ResourceResponse]
    total: int
    page: int
    page_size: int
    has_next: bool


class ResourceUpdateStatus(BaseModel):
    """Schema for updating resource status."""

    status: Literal["new", "curated", "selected", "rejected", "archived"] = Field(
        ...,
        description="New status for the resource",
    )


# ============================================================================
# Pagination and Filtering
# ============================================================================


class PaginationParams(BaseModel):
    """Common pagination parameters."""

    page: int = Field(default=1, ge=1, description="Page number (1-indexed)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")


class ResourceFilterParams(PaginationParams):
    """Resource filtering parameters."""

    status: Literal["new", "curated", "selected", "rejected", "archived"] | None = Field(
        default=None,
        description="Filter by status",
    )
    min_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="Minimum relevance score",
    )
    source_id: UUID | None = Field(
        default=None,
        description="Filter by source ID",
    )
    search: str | None = Field(
        default=None,
        max_length=500,
        description="Full-text search query",
    )
    exclude_duplicates: bool = Field(
        default=True,
        description="Exclude resources marked as duplicates",
    )


# ============================================================================
# Error Responses
# ============================================================================


class ErrorResponse(BaseModel):
    """Standard error response."""

    detail: str = Field(..., description="Error message")
    error_code: str | None = Field(default=None, description="Optional error code")
