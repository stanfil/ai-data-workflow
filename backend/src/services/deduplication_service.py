"""Deduplication service using vector embeddings and pgvector."""

from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..config.settings import settings
from ..models.resource import Resource
from .embedding_service import EmbeddingService

logger = get_logger(__name__)


class DeduplicationService:
    """Service for detecting near-duplicate content using embeddings."""

    def __init__(self, embedding_service: EmbeddingService):
        self.embedding_service = embedding_service
        self.similarity_threshold = settings.deduplication_similarity_threshold

    async def find_duplicates(
        self,
        session: AsyncSession,
        user_id: UUID,
        embedding: list[float],
        exclude_resource_id: UUID | None = None,
    ) -> list[tuple[Resource, float]]:
        """Find resources with similar embeddings.

        Args:
            session: Database session
            user_id: User ID to search within
            embedding: Query embedding vector
            exclude_resource_id: Optional resource ID to exclude from results

        Returns:
            List of (resource, similarity_score) tuples for duplicates above threshold
        """
        logger.info(
            "Searching for duplicate resources",
            user_id=str(user_id),
            threshold=self.similarity_threshold,
        )

        # Build query using pgvector cosine similarity
        # Note: pgvector's <=> operator returns cosine distance (0 = identical, 2 = opposite)
        # We need to convert to similarity: similarity = 1 - (distance / 2)
        query = select(
            Resource,
            (1 - (Resource.embedding.cosine_distance(embedding) / 2)).label("similarity"),
        ).where(
            Resource.user_id == user_id,
            Resource.embedding.isnot(None),
            Resource.is_duplicate == False,  # Only check against non-duplicates
        )

        # Exclude specific resource if provided
        if exclude_resource_id:
            query = query.where(Resource.id != exclude_resource_id)

        # Filter by similarity threshold
        # pgvector distance: if similarity >= threshold, then distance <= 2 * (1 - threshold)
        max_distance = 2 * (1 - self.similarity_threshold)
        query = query.where(Resource.embedding.cosine_distance(embedding) <= max_distance)

        # Order by similarity (descending) and limit results
        query = query.order_by(Resource.embedding.cosine_distance(embedding)).limit(10)

        # Execute query
        result = await session.execute(query)
        rows = result.all()

        duplicates = [(row.Resource, row.similarity) for row in rows]

        logger.info(
            "Duplicate search completed",
            duplicates_found=len(duplicates),
            threshold=self.similarity_threshold,
        )

        return duplicates

    async def mark_as_duplicate(
        self,
        session: AsyncSession,
        resource: Resource,
        original_resource: Resource,
        similarity_score: float,
    ) -> None:
        """Mark a resource as a duplicate of another.

        Args:
            session: Database session
            resource: Resource to mark as duplicate
            original_resource: Original resource
            similarity_score: Similarity score between the two
        """
        logger.info(
            "Marking resource as duplicate",
            resource_id=str(resource.id),
            original_id=str(original_resource.id),
            similarity=similarity_score,
        )

        resource.is_duplicate = True
        resource.duplicate_of_id = original_resource.id
        resource.similarity_score = similarity_score
        resource.status = "archived"  # Auto-archive duplicates

        await session.commit()

        logger.info(
            "Resource marked as duplicate",
            resource_id=str(resource.id),
        )

    async def check_and_mark_duplicate(
        self,
        session: AsyncSession,
        resource: Resource,
    ) -> bool:
        """Check if a resource is a duplicate and mark it if found.

        Args:
            session: Database session
            resource: Resource to check

        Returns:
            True if resource was marked as duplicate, False otherwise
        """
        if not resource.embedding:
            logger.warning(
                "Cannot check for duplicates without embedding",
                resource_id=str(resource.id),
            )
            return False

        # Find potential duplicates
        duplicates = await self.find_duplicates(
            session=session,
            user_id=resource.user_id,
            embedding=resource.embedding,
            exclude_resource_id=resource.id,
        )

        if not duplicates:
            logger.info(
                "No duplicates found",
                resource_id=str(resource.id),
            )
            return False

        # Mark as duplicate of the most similar resource
        original_resource, similarity_score = duplicates[0]

        await self.mark_as_duplicate(
            session=session,
            resource=resource,
            original_resource=original_resource,
            similarity_score=similarity_score,
        )

        return True

    async def get_duplicate_stats(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> dict[str, int]:
        """Get deduplication statistics for a user.

        Args:
            session: Database session
            user_id: User ID

        Returns:
            Dictionary with duplicate statistics
        """
        # Count total resources
        total_query = select(func.count(Resource.id)).where(Resource.user_id == user_id)
        total_result = await session.execute(total_query)
        total = total_result.scalar_one()

        # Count duplicates
        duplicate_query = select(func.count(Resource.id)).where(
            Resource.user_id == user_id,
            Resource.is_duplicate == True,
        )
        duplicate_result = await session.execute(duplicate_query)
        duplicates = duplicate_result.scalar_one()

        # Count unique (non-duplicate)
        unique = total - duplicates

        return {
            "total_resources": total,
            "unique_resources": unique,
            "duplicate_resources": duplicates,
            "deduplication_rate": (duplicates / total * 100) if total > 0 else 0,
        }
