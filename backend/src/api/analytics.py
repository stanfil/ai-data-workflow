"""Analytics API endpoints for engagement metrics and cost tracking."""

from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.database import get_session
from ..models.ai_operation_log import AIOperationLog
from ..models.draft import Draft
from ..models.platform_content import PlatformContent
from ..models.published_post import PublishedPost, PublishStatus

router = APIRouter(prefix="/analytics", tags=["Analytics"])


# Response Models
class EngagementSummary(BaseModel):
    """Summary of engagement metrics."""

    total_views: int
    total_likes: int
    total_comments: int
    total_shares: int
    total_saves: int
    posts_with_metrics: int


class PlatformEngagement(BaseModel):
    """Engagement metrics by platform."""

    platform: str
    posts_count: int
    total_views: int
    total_likes: int
    total_comments: int
    avg_engagement_rate: float


class PostEngagement(BaseModel):
    """Engagement metrics for a single post."""

    post_id: UUID
    platform: str
    post_url: str | None
    published_at: datetime | None
    views: int
    likes: int
    comments: int
    shares: int
    saves: int


class CostSummary(BaseModel):
    """Summary of AI operation costs."""

    total_cost: float
    total_tokens: int
    operations_count: int
    cost_by_operation: dict[str, float]
    cost_by_model: dict[str, float]


class DailyCost(BaseModel):
    """Daily cost breakdown."""

    date: str
    cost: float
    tokens: int
    operations: int


# Temporary user ID (to be replaced with auth)
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.get("/engagement", response_model=EngagementSummary)
async def get_engagement_summary(
    days: int = Query(default=30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
) -> EngagementSummary:
    """Get aggregated engagement metrics for published posts."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = (
        select(PublishedPost)
        .join(PlatformContent)
        .join(Draft)
        .where(
            Draft.user_id == TEMP_USER_ID,
            PublishedPost.status == PublishStatus.PUBLISHED,
            PublishedPost.published_at >= cutoff,
        )
    )
    result = await session.execute(query)
    posts = result.scalars().all()

    summary = {
        "total_views": 0,
        "total_likes": 0,
        "total_comments": 0,
        "total_shares": 0,
        "total_saves": 0,
        "posts_with_metrics": 0,
    }

    for post in posts:
        if post.engagement_metrics:
            metrics = post.engagement_metrics
            summary["total_views"] += metrics.get("views", 0)
            summary["total_likes"] += metrics.get("likes", 0)
            summary["total_comments"] += metrics.get("comments", 0)
            summary["total_shares"] += metrics.get("shares", 0)
            summary["total_saves"] += metrics.get("saves", 0)
            summary["posts_with_metrics"] += 1

    return EngagementSummary(**summary)


@router.get("/engagement/by-platform", response_model=list[PlatformEngagement])
async def get_engagement_by_platform(
    days: int = Query(default=30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
) -> list[PlatformEngagement]:
    """Get engagement metrics grouped by platform."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = (
        select(PublishedPost, PlatformContent)
        .join(PlatformContent)
        .join(Draft)
        .where(
            Draft.user_id == TEMP_USER_ID,
            PublishedPost.status == PublishStatus.PUBLISHED,
            PublishedPost.published_at >= cutoff,
        )
    )
    result = await session.execute(query)
    rows = result.all()

    # Group by platform
    platform_data: dict[str, dict] = {}
    for post, content in rows:
        platform = content.platform_type.value
        if platform not in platform_data:
            platform_data[platform] = {
                "posts_count": 0,
                "total_views": 0,
                "total_likes": 0,
                "total_comments": 0,
            }

        platform_data[platform]["posts_count"] += 1
        if post.engagement_metrics:
            metrics = post.engagement_metrics
            platform_data[platform]["total_views"] += metrics.get("views", 0)
            platform_data[platform]["total_likes"] += metrics.get("likes", 0)
            platform_data[platform]["total_comments"] += metrics.get("comments", 0)

    results = []
    for platform, data in platform_data.items():
        total_interactions = data["total_likes"] + data["total_comments"]
        total_views = data["total_views"] or 1  # Avoid division by zero
        avg_engagement_rate = (total_interactions / total_views) * 100

        results.append(
            PlatformEngagement(
                platform=platform,
                posts_count=data["posts_count"],
                total_views=data["total_views"],
                total_likes=data["total_likes"],
                total_comments=data["total_comments"],
                avg_engagement_rate=round(avg_engagement_rate, 2),
            )
        )

    return results


@router.get("/engagement/posts", response_model=list[PostEngagement])
async def get_post_engagement(
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
) -> list[PostEngagement]:
    """Get engagement metrics for individual posts."""
    query = (
        select(PublishedPost, PlatformContent)
        .join(PlatformContent)
        .join(Draft)
        .where(
            Draft.user_id == TEMP_USER_ID,
            PublishedPost.status == PublishStatus.PUBLISHED,
        )
        .order_by(PublishedPost.published_at.desc())
        .limit(limit)
    )
    result = await session.execute(query)
    rows = result.all()

    posts = []
    for post, content in rows:
        metrics = post.engagement_metrics or {}
        posts.append(
            PostEngagement(
                post_id=post.id,
                platform=content.platform_type.value,
                post_url=post.platform_post_url,
                published_at=post.published_at,
                views=metrics.get("views", 0),
                likes=metrics.get("likes", 0),
                comments=metrics.get("comments", 0),
                shares=metrics.get("shares", 0),
                saves=metrics.get("saves", 0),
            )
        )

    return posts


@router.get("/costs", response_model=CostSummary)
async def get_cost_summary(
    days: int = Query(default=30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
) -> CostSummary:
    """Get AI operation cost summary."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = select(AIOperationLog).where(
        AIOperationLog.user_id == TEMP_USER_ID,
        AIOperationLog.created_at >= cutoff,
    )
    result = await session.execute(query)
    logs = result.scalars().all()

    summary = {
        "total_cost": 0.0,
        "total_tokens": 0,
        "operations_count": 0,
        "cost_by_operation": {},
        "cost_by_model": {},
    }

    for log in logs:
        cost = log.estimated_cost or 0.0
        tokens = (log.input_tokens or 0) + (log.output_tokens or 0)

        summary["total_cost"] += cost
        summary["total_tokens"] += tokens
        summary["operations_count"] += 1

        # By operation type
        op_type = log.operation_type
        summary["cost_by_operation"][op_type] = (
            summary["cost_by_operation"].get(op_type, 0) + cost
        )

        # By model
        model = log.model_used or "unknown"
        summary["cost_by_model"][model] = summary["cost_by_model"].get(model, 0) + cost

    summary["total_cost"] = round(summary["total_cost"], 4)
    for key in summary["cost_by_operation"]:
        summary["cost_by_operation"][key] = round(summary["cost_by_operation"][key], 4)
    for key in summary["cost_by_model"]:
        summary["cost_by_model"][key] = round(summary["cost_by_model"][key], 4)

    return CostSummary(**summary)


@router.get("/costs/daily", response_model=list[DailyCost])
async def get_daily_costs(
    days: int = Query(default=30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
) -> list[DailyCost]:
    """Get daily cost breakdown."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = select(AIOperationLog).where(
        AIOperationLog.user_id == TEMP_USER_ID,
        AIOperationLog.created_at >= cutoff,
    )
    result = await session.execute(query)
    logs = result.scalars().all()

    # Group by date
    daily_data: dict[str, dict] = {}
    for log in logs:
        date_str = log.created_at.strftime("%Y-%m-%d")
        if date_str not in daily_data:
            daily_data[date_str] = {"cost": 0.0, "tokens": 0, "operations": 0}

        daily_data[date_str]["cost"] += log.estimated_cost or 0.0
        daily_data[date_str]["tokens"] += (log.input_tokens or 0) + (log.output_tokens or 0)
        daily_data[date_str]["operations"] += 1

    # Sort by date and convert to response
    results = []
    for date_str in sorted(daily_data.keys()):
        data = daily_data[date_str]
        results.append(
            DailyCost(
                date=date_str,
                cost=round(data["cost"], 4),
                tokens=data["tokens"],
                operations=data["operations"],
            )
        )

    return results
