"""Embedding service for semantic similarity and deduplication."""

import time
from typing import Any

from ..config.logging import get_logger
from ..config.settings import settings
from .cost_tracker import CostTracker
from .openrouter_client import OpenRouterClient

logger = get_logger(__name__)


class EmbeddingService:
    """Service for generating text embeddings via OpenRouter."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize embedding service.

        Args:
            cost_tracker: Optional cost tracker for logging operations
        """
        self.cost_tracker = cost_tracker
        self.model = settings.default_embedding_model
        self._timeout = settings.llm_timeout_seconds
        self._client: OpenRouterClient | None = None

    async def _get_client(self) -> OpenRouterClient:
        """Get or create OpenRouter client."""
        if self._client is None:
            self._client = OpenRouterClient(timeout=self._timeout)
        return self._client

    async def generate_embedding(self, text: str) -> list[float]:
        """Generate embedding vector for text content.

        Args:
            text: Text content to embed

        Returns:
            1536-dimensional embedding vector
        """
        start_time = time.time()

        try:
            logger.debug(
                "Generating embedding",
                model=self.model,
                text_length=len(text),
            )

            # Truncate text if too long (ada-002 has 8191 token limit)
            # Rough estimate: 1 token ≈ 4 characters
            max_chars = 30000  # ~7500 tokens
            if len(text) > max_chars:
                text = text[:max_chars]
                logger.warning(
                    "Text truncated for embedding",
                    original_length=len(text),
                    truncated_length=max_chars,
                )

            client = await self._get_client()
            response = await client.create_embedding(
                text=text,
                model=self.model,
            )

            embedding = response["data"][0]["embedding"]
            duration_ms = int((time.time() - start_time) * 1000)
            usage = response.get("usage", {})

            # Track cost
            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="embedding",
                    model_name=self.model,
                    provider="openrouter",
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=0,
                    duration_ms=duration_ms,
                )

            logger.debug(
                "Embedding generated",
                model=self.model,
                dimension=len(embedding),
                duration_ms=duration_ms,
            )

            return embedding

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Embedding generation failed",
                error=str(e),
                model=self.model,
                duration_ms=duration_ms,
            )

            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="embedding",
                    model_name=self.model,
                    provider="openrouter",
                    error_message=str(e),
                    duration_ms=duration_ms,
                )

            raise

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
        # Use numpy for efficient computation
        import numpy as np

        vec1 = np.array(embedding1)
        vec2 = np.array(embedding2)

        # Cosine similarity = dot product / (norm1 * norm2)
        similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

        return float(similarity)

    async def find_similar_embeddings(
        self,
        session: Any,
        query_embedding: list[float],
        threshold: float | None = None,
        limit: int = 10,
    ) -> list[tuple[Any, float]]:
        """Find resources with similar embeddings using pgvector.

        Args:
            session: SQLAlchemy async session
            query_embedding: Query embedding vector
            threshold: Similarity threshold (defaults to settings)
            limit: Maximum number of results

        Returns:
            List of (resource, similarity_score) tuples

        Note:
            This is a placeholder. Actual implementation will be added
            when Resource model is created in T026.
        """
        threshold = threshold or settings.deduplication_similarity_threshold

        logger.info(
            "Searching for similar embeddings",
            threshold=threshold,
            limit=limit,
        )

        # TODO: Implement when Resource model exists (T026)
        # Example query:
        # from sqlalchemy import select, func
        # from ..models.resource import Resource
        #
        # query = (
        #     select(
        #         Resource,
        #         func.cosine_similarity(Resource.embedding, query_embedding).label("similarity")
        #     )
        #     .where(
        #         func.cosine_similarity(Resource.embedding, query_embedding) >= threshold
        #     )
        #     .order_by(desc("similarity"))
        #     .limit(limit)
        # )
        #
        # result = await session.execute(query)
        # return [(row.Resource, row.similarity) for row in result]

        return []

    async def close(self) -> None:
        """Close API client and cleanup resources."""
        if self._client:
            await self._client.close()
            self._client = None
        logger.info("Embedding service closed")
