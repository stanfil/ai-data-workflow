"""Publishing workflow for automated multi-platform content publishing."""

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..models.draft import Draft
from ..models.platform_content import PlatformContent
from ..models.published_post import PublishedPost, PublishStatus
from ..services.platform_service import PlatformService

logger = get_logger(__name__)


class PublishingWorkflow:
    """Orchestrates content publishing across multiple platforms."""

    def __init__(self, session: AsyncSession):
        """Initialize publishing workflow.

        Args:
            session: Database session
        """
        self.session = session
        self.platform_service = PlatformService()

    async def close(self) -> None:
        """Close resources."""
        await self.platform_service.close()

    async def schedule_publish(
        self,
        platform_content_id: UUID,
        user_id: UUID,
        scheduled_at: datetime | None = None,
    ) -> PublishedPost:
        """Schedule content for publishing.

        Args:
            platform_content_id: ID of the platform content to publish
            user_id: User ID for authorization
            scheduled_at: When to publish (None = immediate)

        Returns:
            Created PublishedPost record
        """
        # Verify content exists and belongs to user
        query = (
            select(PlatformContent)
            .join(Draft)
            .where(
                PlatformContent.id == platform_content_id,
                Draft.user_id == user_id,
            )
        )
        result = await self.session.execute(query)
        content = result.scalar_one_or_none()

        if not content:
            raise ValueError("Platform content not found")

        if not content.is_approved:
            raise ValueError("Platform content must be approved before publishing")

        # Create scheduled post
        published_post = PublishedPost(
            platform_content_id=platform_content_id,
            scheduled_at=scheduled_at,
            status=PublishStatus.SCHEDULED,
        )

        self.session.add(published_post)
        await self.session.commit()
        await self.session.refresh(published_post)

        logger.info(
            "Post scheduled",
            post_id=str(published_post.id),
            platform=content.platform_type.value,
            scheduled_at=scheduled_at.isoformat() if scheduled_at else "immediate",
        )

        return published_post

    async def publish_post(self, post_id: UUID) -> PublishedPost:
        """Publish a single post immediately.

        Args:
            post_id: ID of the PublishedPost to publish

        Returns:
            Updated PublishedPost
        """
        # Load post with content
        query = (
            select(PublishedPost)
            .where(PublishedPost.id == post_id)
        )
        result = await self.session.execute(query)
        post = result.scalar_one_or_none()

        if not post:
            raise ValueError("Published post not found")

        # Load platform content
        content_query = select(PlatformContent).where(
            PlatformContent.id == post.platform_content_id
        )
        content_result = await self.session.execute(content_query)
        content = content_result.scalar_one_or_none()

        if not content:
            raise ValueError("Platform content not found")

        # Mark as publishing
        post.mark_publishing()
        await self.session.commit()

        try:
            # Call platform adapter
            publish_result = await self.platform_service.publish(
                platform=content.platform_type.value,
                content=content.final_content,
                metadata=content.platform_metadata or {},
            )

            if publish_result.success:
                post.mark_published(
                    post_id=publish_result.post_id or "",
                    post_url=publish_result.post_url or "",
                )
                logger.info(
                    "Post published successfully",
                    post_id=str(post.id),
                    platform=content.platform_type.value,
                    platform_post_url=publish_result.post_url,
                )
            else:
                post.mark_failed(publish_result.error or "Unknown error")
                logger.error(
                    "Post publish failed",
                    post_id=str(post.id),
                    platform=content.platform_type.value,
                    error=publish_result.error,
                )

        except Exception as e:
            post.mark_failed(str(e))
            logger.error(
                "Post publish exception",
                post_id=str(post.id),
                error=str(e),
            )

        await self.session.commit()
        await self.session.refresh(post)
        return post

    async def publish_due_posts(self) -> dict:
        """Publish all posts that are due.

        Returns:
            Summary of publishing results
        """
        now = datetime.now(timezone.utc)

        # Find due posts
        query = select(PublishedPost).where(
            PublishedPost.status == PublishStatus.SCHEDULED,
            (PublishedPost.scheduled_at.is_(None)) | (PublishedPost.scheduled_at <= now),
        )
        result = await self.session.execute(query)
        due_posts = result.scalars().all()

        logger.info("Found due posts", count=len(due_posts))

        results = {
            "total": len(due_posts),
            "published": 0,
            "failed": 0,
            "errors": [],
        }

        for post in due_posts:
            try:
                updated_post = await self.publish_post(post.id)
                if updated_post.status == PublishStatus.PUBLISHED:
                    results["published"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append({
                        "post_id": str(post.id),
                        "error": updated_post.last_error,
                    })
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "post_id": str(post.id),
                    "error": str(e),
                })

        return results

    async def retry_failed_posts(self) -> dict:
        """Retry all failed posts that have retries remaining.

        Returns:
            Summary of retry results
        """
        # Find retryable posts
        query = select(PublishedPost).where(
            PublishedPost.status == PublishStatus.FAILED,
            PublishedPost.retry_count < PublishedPost.max_retries,
        )
        result = await self.session.execute(query)
        failed_posts = result.scalars().all()

        logger.info("Found retryable posts", count=len(failed_posts))

        results = {
            "total": len(failed_posts),
            "published": 0,
            "failed": 0,
        }

        for post in failed_posts:
            # Reset to scheduled for retry
            post.status = PublishStatus.SCHEDULED
            await self.session.commit()

            try:
                updated_post = await self.publish_post(post.id)
                if updated_post.status == PublishStatus.PUBLISHED:
                    results["published"] += 1
                else:
                    results["failed"] += 1
            except Exception:
                results["failed"] += 1

        return results

    async def collect_metrics(self, hours_old: int = 24) -> dict:
        """Collect engagement metrics for published posts.

        Args:
            hours_old: Minimum age of posts to collect metrics for

        Returns:
            Summary of metrics collection
        """
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_old)

        # Find published posts older than cutoff
        query = (
            select(PublishedPost)
            .where(
                PublishedPost.status == PublishStatus.PUBLISHED,
                PublishedPost.published_at <= cutoff,
            )
        )
        result = await self.session.execute(query)
        posts = result.scalars().all()

        logger.info("Collecting metrics", post_count=len(posts))

        results = {"total": len(posts), "updated": 0}

        for post in posts:
            if not post.platform_post_id:
                continue

            # Load platform content
            content_query = select(PlatformContent).where(
                PlatformContent.id == post.platform_content_id
            )
            content_result = await self.session.execute(content_query)
            content = content_result.scalar_one_or_none()

            if not content:
                continue

            try:
                metrics = await self.platform_service.get_metrics(
                    platform=content.platform_type.value,
                    post_id=post.platform_post_id,
                )

                if metrics:
                    post.update_metrics(metrics.to_dict())
                    results["updated"] += 1

            except Exception as e:
                logger.error(
                    "Metrics collection failed",
                    post_id=str(post.id),
                    error=str(e),
                )

        await self.session.commit()
        return results

    async def get_post(self, post_id: UUID, user_id: UUID) -> PublishedPost | None:
        """Get a published post by ID.

        Args:
            post_id: Post ID
            user_id: User ID for authorization

        Returns:
            PublishedPost or None
        """
        query = (
            select(PublishedPost)
            .join(PlatformContent)
            .join(Draft)
            .where(
                PublishedPost.id == post_id,
                Draft.user_id == user_id,
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_posts(
        self,
        user_id: UUID,
        status: PublishStatus | None = None,
        platform_content_id: UUID | None = None,
    ) -> list[PublishedPost]:
        """List published posts for a user.

        Args:
            user_id: User ID
            status: Optional status filter
            platform_content_id: Optional platform content filter

        Returns:
            List of PublishedPost records
        """
        query = (
            select(PublishedPost)
            .join(PlatformContent)
            .join(Draft)
            .where(Draft.user_id == user_id)
            .order_by(PublishedPost.created_at.desc())
        )

        if status:
            query = query.where(PublishedPost.status == status)

        if platform_content_id:
            query = query.where(PublishedPost.platform_content_id == platform_content_id)

        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def cancel_post(self, post_id: UUID, user_id: UUID) -> PublishedPost:
        """Cancel a scheduled post.

        Args:
            post_id: Post ID
            user_id: User ID for authorization

        Returns:
            Updated PublishedPost
        """
        post = await self.get_post(post_id, user_id)
        if not post:
            raise ValueError("Post not found")

        if post.status != PublishStatus.SCHEDULED:
            raise ValueError("Only scheduled posts can be cancelled")

        post.cancel()
        await self.session.commit()
        await self.session.refresh(post)

        logger.info("Post cancelled", post_id=str(post_id))
        return post
