"""Content collection and curation workflow orchestrator."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..db.database import get_db_session
from ..models.content_source import ContentSource
from ..models.resource import Resource
from ..models.user_preferences import UserPreferences
from ..services.content_fetcher import ContentFetcher
from ..services.cost_tracker import CostTracker
from ..services.curation_service import CurationService
from ..services.deduplication_service import DeduplicationService
from ..services.embedding_service import EmbeddingService
from ..services.llm_service import LLMService

logger = get_logger(__name__)


class CollectionWorkflow:
    """Orchestrates the complete content collection and curation workflow."""

    def __init__(self, session: AsyncSession | None = None):
        self.content_fetcher = ContentFetcher()
        self._session = session

    async def run_for_source(
        self,
        source_id: UUID,
        session: AsyncSession | None = None,
    ) -> dict[str, int]:
        """Run collection workflow for a single content source.

        Workflow steps:
        1. Fetch content from source
        2. Store as resources
        3. Generate embeddings
        4. Check for duplicates
        5. Generate AI summary and score
        6. Update source status

        Args:
            source_id: Content source UUID
            session: Optional database session (creates new if None)

        Returns:
            Statistics about the collection run
        """
        logger.info("Starting collection workflow", source_id=str(source_id))

        # Use provided session or create new one
        if session:
            return await self._run_workflow(source_id, session)
        else:
            async with get_db_session() as session:
                return await self._run_workflow(source_id, session)

    async def _run_workflow(
        self,
        source_id: UUID,
        session: AsyncSession,
    ) -> dict[str, int]:
        """Internal workflow execution.

        Args:
            source_id: Content source UUID
            session: Database session

        Returns:
            Collection statistics
        """
        stats = {
            "fetched": 0,
            "created": 0,
            "duplicates": 0,
            "curated": 0,
            "errors": 0,
        }

        try:
            # Fetch content source
            query = select(ContentSource).where(ContentSource.id == source_id)
            result = await session.execute(query)
            source = result.scalar_one_or_none()

            if not source:
                logger.error("Content source not found", source_id=str(source_id))
                return stats

            if source.status != "active":
                logger.info(
                    "Skipping inactive source",
                    source_id=str(source_id),
                    status=source.status,
                )
                return stats

            # Initialize services
            cost_tracker = CostTracker(session)
            embedding_service = EmbeddingService(cost_tracker)
            llm_service = LLMService(cost_tracker)
            dedup_service = DeduplicationService(embedding_service)
            curation_service = CurationService(llm_service, embedding_service, cost_tracker)

            # Fetch user preferences
            pref_query = select(UserPreferences).where(
                UserPreferences.user_id == source.user_id
            )
            pref_result = await session.execute(pref_query)
            user_prefs = pref_result.scalar_one_or_none()

            # Step 1: Fetch content from source
            logger.info("Fetching content", source_id=str(source_id))

            try:
                items = await self.content_fetcher.fetch(
                    source_type=source.source_type,
                    url_or_keyword=source.url_or_keyword,
                    max_items=source.max_items_per_fetch,
                )
                stats["fetched"] = len(items)

                logger.info(
                    "Content fetched",
                    source_id=str(source_id),
                    items_count=len(items),
                )

            except Exception as e:
                logger.error(
                    "Content fetch failed",
                    source_id=str(source_id),
                    error=str(e),
                )
                source.status = "error"
                source.last_error = str(e)
                source.error_count += 1
                await session.commit()
                stats["errors"] += 1
                return stats

            # Step 2-5: Process each item
            for item in items:
                try:
                    # Check if URL already exists
                    url_query = select(Resource).where(
                        Resource.user_id == source.user_id,
                        Resource.url == item.url,
                    )
                    url_result = await session.execute(url_query)
                    existing = url_result.scalar_one_or_none()

                    if existing:
                        logger.debug("Resource already exists", url=item.url)
                        continue

                    # Create resource
                    resource = Resource(
                        source_id=source.id,
                        user_id=source.user_id,
                        title=item.title,
                        url=item.url,
                        content=item.content,
                        author=item.author,
                        published_at=item.published_at,
                        raw_metadata=item.raw_metadata,
                        status="new",
                    )

                    session.add(resource)
                    await session.flush()  # Get resource ID
                    stats["created"] += 1

                    # Curate resource (embedding + summary + score)
                    await curation_service.curate_resource(
                        session=session,
                        resource=resource,
                        user_preferences=user_prefs,
                    )
                    stats["curated"] += 1

                    # Check for duplicates
                    is_duplicate = await dedup_service.check_and_mark_duplicate(
                        session=session,
                        resource=resource,
                    )

                    if is_duplicate:
                        stats["duplicates"] += 1

                except Exception as e:
                    logger.error(
                        "Failed to process item",
                        url=item.url,
                        error=str(e),
                    )
                    stats["errors"] += 1
                    continue

            # Update source status
            source.last_fetched_at = datetime.utcnow()
            source.last_error = None
            source.error_count = 0
            source.status = "active"

            await session.commit()

            logger.info(
                "Collection workflow completed",
                source_id=str(source_id),
                stats=stats,
            )

            return stats

        except Exception as e:
            logger.error(
                "Collection workflow failed",
                source_id=str(source_id),
                error=str(e),
            )
            stats["errors"] += 1
            return stats


    async def run_collection_for_all_users(self) -> dict[str, int]:
        """Run collection workflow for all active sources across all users.

        This is called by the scheduler to process all active sources.

        Returns:
            Aggregated statistics from all collection runs
        """
        total_stats = {
            "total_sources": 0,
            "new_resources": 0,
            "duplicates": 0,
            "errors": 0,
        }

        session = self._session
        if not session:
            logger.error("No database session provided for scheduled collection")
            return total_stats

        try:
            # Fetch all active sources
            query = select(ContentSource).where(ContentSource.status == "active")
            result = await session.execute(query)
            sources = result.scalars().all()

            total_stats["total_sources"] = len(sources)
            logger.info("Processing active sources", count=len(sources))

            for source in sources:
                try:
                    stats = await self._run_workflow(source.id, session)
                    total_stats["new_resources"] += stats.get("created", 0)
                    total_stats["duplicates"] += stats.get("duplicates", 0)
                    total_stats["errors"] += stats.get("errors", 0)
                except Exception as e:
                    logger.error(
                        "Failed to process source",
                        source_id=str(source.id),
                        error=str(e),
                    )
                    total_stats["errors"] += 1

            return total_stats

        except Exception as e:
            logger.error("Collection for all users failed", error=str(e))
            return total_stats


# Global workflow instance
collection_workflow = CollectionWorkflow()
