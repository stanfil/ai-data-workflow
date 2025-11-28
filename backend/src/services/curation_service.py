"""AI-powered curation service for resource summarization and scoring."""

from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..models.resource import Resource
from ..models.user_preferences import UserPreferences
from .cost_tracker import CostTracker
from .embedding_service import EmbeddingService
from .llm_service import LLMService

logger = get_logger(__name__)


class CurationService:
    """Service for AI-powered content curation."""

    def __init__(
        self,
        llm_service: LLMService,
        embedding_service: EmbeddingService,
        cost_tracker: CostTracker,
    ):
        self.llm_service = llm_service
        self.embedding_service = embedding_service
        self.cost_tracker = cost_tracker

    async def curate_resource(
        self,
        session: AsyncSession,
        resource: Resource,
        user_preferences: UserPreferences | None = None,
    ) -> None:
        """Curate a resource with AI-generated summary, score, and embedding.

        Args:
            session: Database session
            resource: Resource to curate
            user_preferences: Optional user preferences for personalized curation
        """
        logger.info(
            "Curating resource",
            resource_id=str(resource.id),
            title=resource.title[:100],
        )

        try:
            # Generate embedding for content
            content_for_embedding = f"{resource.title}\n\n{resource.content}"
            resource.embedding = await self.embedding_service.generate_embedding(
                content_for_embedding
            )

            # Generate AI summary
            resource.ai_summary = await self.llm_service.generate_summary(
                content=resource.content,
                max_tokens=150,
            )

            # Generate relevance score
            user_topics = []
            if user_preferences:
                user_topics = user_preferences.preferred_topics

            resource.relevance_score = await self.llm_service.score_relevance(
                content=resource.content,
                user_topics=user_topics,
            )

            # Extract topic tags (simple keyword extraction for now)
            # TODO: Enhance with proper NER or LLM-based extraction
            resource.topic_tags = self._extract_simple_tags(resource.content, user_topics)

            # Update curation metadata
            resource.status = "curated"
            resource.curated_at = datetime.utcnow()

            await session.commit()

            logger.info(
                "Resource curated successfully",
                resource_id=str(resource.id),
                relevance_score=resource.relevance_score,
                tags_count=len(resource.topic_tags),
            )

        except Exception as e:
            logger.error(
                "Resource curation failed",
                resource_id=str(resource.id),
                error=str(e),
            )
            # Don't re-raise - allow partial curation
            resource.status = "new"  # Keep as new if curation fails
            await session.commit()

    def _extract_simple_tags(self, content: str, user_topics: list[str]) -> list[str]:
        """Extract simple topic tags from content.

        Args:
            content: Text content
            user_topics: User's preferred topics

        Returns:
            List of matching tags
        """
        tags = []
        content_lower = content.lower()

        # Check which user topics are mentioned in content
        for topic in user_topics:
            if topic.lower() in content_lower:
                tags.append(topic)

        # Limit to top 5 tags
        return tags[:5]

    async def batch_curate_resources(
        self,
        session: AsyncSession,
        resource_ids: list[UUID],
        user_preferences: UserPreferences | None = None,
    ) -> dict[str, int]:
        """Curate multiple resources in batch.

        Args:
            session: Database session
            resource_ids: List of resource IDs to curate
            user_preferences: Optional user preferences

        Returns:
            Dictionary with curation statistics
        """
        logger.info(
            "Starting batch curation",
            resource_count=len(resource_ids),
        )

        success_count = 0
        error_count = 0

        for resource_id in resource_ids:
            from sqlalchemy import select

            # Fetch resource
            query = select(Resource).where(Resource.id == resource_id)
            result = await session.execute(query)
            resource = result.scalar_one_or_none()

            if not resource:
                logger.warning("Resource not found", resource_id=str(resource_id))
                error_count += 1
                continue

            # Skip if already curated
            if resource.status == "curated":
                logger.info("Resource already curated", resource_id=str(resource_id))
                success_count += 1
                continue

            try:
                await self.curate_resource(
                    session=session,
                    resource=resource,
                    user_preferences=user_preferences,
                )
                success_count += 1

            except Exception as e:
                logger.error(
                    "Failed to curate resource",
                    resource_id=str(resource_id),
                    error=str(e),
                )
                error_count += 1

        logger.info(
            "Batch curation completed",
            total=len(resource_ids),
            success=success_count,
            errors=error_count,
        )

        return {
            "total": len(resource_ids),
            "success": success_count,
            "errors": error_count,
        }
