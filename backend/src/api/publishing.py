"""Publishing API endpoints for scheduling and managing published posts."""

from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.database import get_session
from ..models.published_post import PublishStatus
from ..workflows.publishing_workflow import PublishingWorkflow

router = APIRouter(prefix="/publishing", tags=["Publishing"])


# Request/Response Models
class SchedulePublishRequest(BaseModel):
    """Request to schedule content for publishing."""

    platform_content_id: UUID = Field(..., description="Platform content to publish")
    scheduled_at: datetime | None = Field(
        None,
        description="When to publish (None = immediate)",
    )


class PublishedPostResponse(BaseModel):
    """Response for a published post."""

    id: UUID
    platform_content_id: UUID
    scheduled_at: datetime | None
    published_at: datetime | None
    status: str
    retry_count: int
    last_error: str | None
    platform_post_id: str | None
    platform_post_url: str | None
    engagement_metrics: dict[str, Any] | None
    metrics_updated_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PublishingStatsResponse(BaseModel):
    """Response for publishing statistics."""

    total_scheduled: int
    total_published: int
    total_failed: int
    posts_by_status: dict[str, int]


# Temporary user ID (to be replaced with auth)
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


def _post_to_response(post) -> PublishedPostResponse:
    """Convert PublishedPost to response."""
    return PublishedPostResponse(
        id=post.id,
        platform_content_id=post.platform_content_id,
        scheduled_at=post.scheduled_at,
        published_at=post.published_at,
        status=post.status.value,
        retry_count=post.retry_count,
        last_error=post.last_error,
        platform_post_id=post.platform_post_id,
        platform_post_url=post.platform_post_url,
        engagement_metrics=post.engagement_metrics,
        metrics_updated_at=post.metrics_updated_at,
        created_at=post.created_at,
        updated_at=post.updated_at,
    )


@router.post("/schedule", response_model=PublishedPostResponse)
async def schedule_publish(
    request: SchedulePublishRequest,
    session: AsyncSession = Depends(get_session),
) -> PublishedPostResponse:
    """Schedule platform content for publishing."""
    workflow = PublishingWorkflow(session)

    try:
        post = await workflow.schedule_publish(
            platform_content_id=request.platform_content_id,
            user_id=TEMP_USER_ID,
            scheduled_at=request.scheduled_at,
        )
        return _post_to_response(post)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await workflow.close()


@router.get("/posts", response_model=list[PublishedPostResponse])
async def list_published_posts(
    status: str | None = None,
    platform_content_id: UUID | None = None,
    session: AsyncSession = Depends(get_session),
) -> list[PublishedPostResponse]:
    """List published posts with optional filters."""
    workflow = PublishingWorkflow(session)

    try:
        status_filter = PublishStatus(status) if status else None
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    try:
        posts = await workflow.list_posts(
            user_id=TEMP_USER_ID,
            status=status_filter,
            platform_content_id=platform_content_id,
        )
        return [_post_to_response(p) for p in posts]
    finally:
        await workflow.close()


@router.get("/posts/{post_id}", response_model=PublishedPostResponse)
async def get_published_post(
    post_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PublishedPostResponse:
    """Get a specific published post."""
    workflow = PublishingWorkflow(session)

    try:
        post = await workflow.get_post(post_id, TEMP_USER_ID)
        if not post:
            raise HTTPException(status_code=404, detail="Post not found")
        return _post_to_response(post)
    finally:
        await workflow.close()


@router.post("/posts/{post_id}/publish", response_model=PublishedPostResponse)
async def publish_now(
    post_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PublishedPostResponse:
    """Publish a scheduled post immediately."""
    workflow = PublishingWorkflow(session)

    try:
        post = await workflow.publish_post(post_id)
        return _post_to_response(post)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await workflow.close()


@router.post("/posts/{post_id}/cancel", response_model=PublishedPostResponse)
async def cancel_scheduled_post(
    post_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PublishedPostResponse:
    """Cancel a scheduled post."""
    workflow = PublishingWorkflow(session)

    try:
        post = await workflow.cancel_post(post_id, TEMP_USER_ID)
        return _post_to_response(post)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await workflow.close()


@router.post("/retry-failed")
async def retry_failed_posts(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Retry all failed posts that have retries remaining."""
    workflow = PublishingWorkflow(session)

    try:
        result = await workflow.retry_failed_posts()
        return result
    finally:
        await workflow.close()


@router.get("/stats", response_model=PublishingStatsResponse)
async def get_publishing_stats(
    session: AsyncSession = Depends(get_session),
) -> PublishingStatsResponse:
    """Get publishing statistics."""
    workflow = PublishingWorkflow(session)

    try:
        posts = await workflow.list_posts(TEMP_USER_ID)

        stats = {
            "total_scheduled": 0,
            "total_published": 0,
            "total_failed": 0,
            "posts_by_status": {},
        }

        for post in posts:
            status = post.status.value
            stats["posts_by_status"][status] = stats["posts_by_status"].get(status, 0) + 1

            if post.status == PublishStatus.SCHEDULED:
                stats["total_scheduled"] += 1
            elif post.status == PublishStatus.PUBLISHED:
                stats["total_published"] += 1
            elif post.status == PublishStatus.FAILED:
                stats["total_failed"] += 1

        return PublishingStatsResponse(**stats)
    finally:
        await workflow.close()
