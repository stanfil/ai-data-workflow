"""Deduplication agent using pgvector cosine similarity."""

from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..config.settings import settings
from ..models.resource import Resource
from ..services.cost_tracker import CostTracker
from ..services.embedding_service import EmbeddingService

logger = get_logger(__name__)


class DeduplicationAgent:
    """Agent for detecting duplicate content using vector embeddings."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize deduplication agent.

        Args:
            cost_tracker: Optional cost tracker for logging AI operations
        """
        self.cost_tracker = cost_tracker
        self.embedding_service = EmbeddingService(cost_tracker=cost_tracker)
        self.similarity_threshold = settings.deduplication_similarity_threshold

    async def generate_embedding(self, text: str) -> list[float]:
        """Generate embedding vector for text content.

        Args:
            text: Text content to embed

        Returns:
            1536-dimensional embedding vector
        """
        return await self.embedding_service.generate_embedding(text)

    async def find_duplicates(
        self,
        session: AsyncSession,
        embedding: list[float],
        user_id: UUID,
        exclude_resource_id: UUID | None = None,
        threshold: float | None = None,
        limit: int = 5,
    ) -> list[tuple[Resource, float]]:
        """Find resources with similar embeddings using pgvector.

        Args:
            session: SQLAlchemy async session
            embedding: Query embedding vector
            user_id: User ID to filter by
            exclude_resource_id: Resource ID to exclude from results
            threshold: Similarity threshold (defaults to settings)
            limit: Maximum number of results

        Returns:
            List of (resource, similarity_score) tuples
        """
        threshold = threshold or self.similarity_threshold

        logger.info(
            "Searching for duplicates",
            user_id=str(user_id),
            threshold=threshold,
            limit=limit,
        )

        # Build the query using pgvector's cosine distance operator
        # Cosine similarity = 1 - cosine distance
        embedding_str = f"[{','.join(str(x) for x in embedding)}]"

        query = text("""
            SELECT
                r.*,
                1 - (r.embedding <=> :embedding::vector) as similarity
            FROM resources r
            WHERE r.user_id = :user_id
                AND 1 - (r.embedding <=> :embedding::vector) > :threshold
                AND (:exclude_id IS NULL OR r.id != :exclude_id)
            ORDER BY similarity DESC
            LIMIT :limit
        """)

        result = await session.execute(
            query,
            {
                "embedding": embedding_str,
                "user_id": user_id,
                "threshold": threshold,
                "exclude_id": exclude_resource_id,
                "limit": limit,
            },
        )

        rows = result.fetchall()
        duplicates = []

        for row in rows:
            # Construct Resource from row
            resource = Resource(
                id=row.id,
                user_id=row.user_id,
                source_id=row.source_id,
                title=row.title,
                content=row.content,
                url=row.url,
                embedding=row.embedding,
                relevance_score=row.relevance_score,
                ai_summary=row.ai_summary,
                topic_tags=row.topic_tags,
                status=row.status,
                collected_at=row.collected_at,
                created_at=row.created_at,
            )
            duplicates.append((resource, row.similarity))

        logger.info(
            "Duplicate search complete",
            found_count=len(duplicates),
            threshold=threshold,
        )

        return duplicates

    async def is_duplicate(
        self,
        session: AsyncSession,
        content: str,
        user_id: UUID,
        threshold: float | None = None,
    ) -> tuple[bool, Resource | None, float]:
        """Check if content is a duplicate of existing resources.

        Args:
            session: SQLAlchemy async session
            content: Text content to check
            user_id: User ID to filter by
            threshold: Similarity threshold (defaults to settings)

        Returns:
            Tuple of (is_duplicate, matching_resource, similarity_score)
        """
        threshold = threshold or self.similarity_threshold

        logger.info(
            "Checking for duplicate content",
            content_length=len(content),
            user_id=str(user_id),
        )

        # Generate embedding for the new content
        embedding = await self.generate_embedding(content)

        # Find similar resources
        duplicates = await self.find_duplicates(
            session=session,
            embedding=embedding,
            user_id=user_id,
            threshold=threshold,
            limit=1,
        )

        if duplicates:
            resource, similarity = duplicates[0]
            logger.info(
                "Duplicate found",
                resource_id=str(resource.id),
                similarity=similarity,
            )
            return True, resource, similarity

        logger.info("No duplicate found")
        return False, None, 0.0

    async def compute_similarity(
        self,
        embedding1: list[float],
        embedding2: list[float],
    ) -> float:
        """Compute cosine similarity between two embeddings.

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score (0.0 to 1.0)
        """
        return await self.embedding_service.compute_similarity(embedding1, embedding2)

    async def close(self) -> None:
        """Close the agent and release resources."""
        await self.embedding_service.close()
        logger.info("Deduplication agent closed")
