"""LLM service wrapper using OpenRouter unified gateway."""

import time
from typing import Any

from ..config.logging import get_logger
from ..config.settings import settings
from .cost_tracker import CostTracker
from .openrouter_client import OpenRouterClient

logger = get_logger(__name__)


class LLMService:
    """Unified interface for LLM operations via OpenRouter."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize LLM service.

        Args:
            cost_tracker: Optional cost tracker for logging operations
        """
        self.cost_tracker = cost_tracker
        self._timeout = settings.llm_timeout_seconds
        self._client: OpenRouterClient | None = None

    async def _get_client(self) -> OpenRouterClient:
        """Get or create OpenRouter client."""
        if self._client is None:
            self._client = OpenRouterClient(
                timeout=self._timeout,
            )
        return self._client

    async def generate_summary(
        self,
        content: str,
        model: str | None = None,
        max_tokens: int = 150,
    ) -> str:
        """Generate a concise 2-3 sentence summary of content.

        Args:
            content: Text content to summarize
            model: Optional model override (defaults to settings)
            max_tokens: Maximum tokens for summary

        Returns:
            Generated summary text
        """
        model = model or settings.default_summarization_model
        start_time = time.time()

        try:
            logger.info(
                "Generating summary",
                model=model,
                content_length=len(content),
            )

            client = await self._get_client()
            response = await client.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a content summarization expert. "
                            "Generate a concise 2-3 sentence summary that captures "
                            "the key points and relevance for content creators."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"Summarize this content:\n\n{content}",
                    },
                ],
                model=model,
                max_tokens=max_tokens,
                temperature=0.3,
                task_type="summarization",
            )

            summary = response["choices"][0]["message"]["content"] or ""
            duration_ms = int((time.time() - start_time) * 1000)
            usage = response.get("usage", {})

            # Track cost
            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="summarization",
                    model_name=response.get("model", model),
                    provider="openrouter",
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    duration_ms=duration_ms,
                )

            logger.info(
                "Summary generated",
                model=response.get("model", model),
                summary_length=len(summary),
                duration_ms=duration_ms,
            )

            return summary

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Summary generation failed",
                error=str(e),
                model=model,
                duration_ms=duration_ms,
            )

            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="summarization",
                    model_name=model,
                    provider="openrouter",
                    error_message=str(e),
                    duration_ms=duration_ms,
                )

            raise

    async def score_relevance(
        self,
        content: str,
        user_topics: list[str],
        model: str | None = None,
    ) -> float:
        """Score content relevance to user topics on a 0-100 scale.

        Args:
            content: Text content to score
            user_topics: List of user's preferred topics
            model: Optional model override (defaults to settings)

        Returns:
            Relevance score from 0-100
        """
        model = model or settings.default_summarization_model
        start_time = time.time()

        try:
            logger.info(
                "Scoring relevance",
                model=model,
                topics=user_topics,
            )

            topics_str = ", ".join(user_topics) if user_topics else "general content creation"

            client = await self._get_client()
            response = await client.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a content relevance scoring expert. "
                            "Score how relevant content is to a creator's interests on a 0-100 scale. "
                            "Return ONLY a number between 0 and 100, nothing else."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"User topics: {topics_str}\n\n"
                            f"Content to score:\n{content}\n\n"
                            f"Relevance score (0-100):"
                        ),
                    },
                ],
                model=model,
                max_tokens=10,
                temperature=0.1,
                task_type="scoring",
            )

            score_text = response["choices"][0]["message"]["content"] or "0"
            # Extract number from response (handle cases like "85" or "Score: 85")
            import re
            numbers = re.findall(r'\d+(?:\.\d+)?', score_text)
            score = float(numbers[0]) if numbers else 0.0

            if not 0 <= score <= 100:
                score = max(0, min(100, score))  # Clamp to valid range

            duration_ms = int((time.time() - start_time) * 1000)
            usage = response.get("usage", {})

            # Track cost
            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="scoring",
                    model_name=response.get("model", model),
                    provider="openrouter",
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    duration_ms=duration_ms,
                )

            logger.info(
                "Relevance scored",
                model=response.get("model", model),
                score=score,
                duration_ms=duration_ms,
            )

            return score

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Relevance scoring failed",
                error=str(e),
                model=model,
                duration_ms=duration_ms,
            )

            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="scoring",
                    model_name=model,
                    provider="openrouter",
                    error_message=str(e),
                    duration_ms=duration_ms,
                )

            raise

    async def generate_draft(
        self,
        prompt: str,
        model: str | None = None,
        max_tokens: int = 2000,
        system_prompt: str | None = None,
    ) -> str:
        """Generate content draft.

        Args:
            prompt: User prompt describing desired content
            model: Optional model override (defaults to settings)
            max_tokens: Maximum tokens for draft
            system_prompt: Optional system prompt for customization

        Returns:
            Generated draft text
        """
        model = model or settings.default_draft_model
        start_time = time.time()

        try:
            logger.info(
                "Generating draft",
                model=model,
                max_tokens=max_tokens,
            )

            system = system_prompt or (
                "You are an expert content creator. Generate high-quality, "
                "engaging content based on the user's requirements."
            )

            client = await self._get_client()
            response = await client.chat_completion(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                model=model,
                max_tokens=max_tokens,
                temperature=0.7,
                task_type="drafting",
            )

            draft = response["choices"][0]["message"]["content"] or ""
            duration_ms = int((time.time() - start_time) * 1000)
            usage = response.get("usage", {})

            # Track cost
            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="drafting",
                    model_name=response.get("model", model),
                    provider="openrouter",
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                    duration_ms=duration_ms,
                )

            logger.info(
                "Draft generated",
                model=response.get("model", model),
                draft_length=len(draft),
                duration_ms=duration_ms,
            )

            return draft

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "Draft generation failed",
                error=str(e),
                model=model,
                duration_ms=duration_ms,
            )

            if self.cost_tracker:
                await self.cost_tracker.log_operation(
                    operation_type="drafting",
                    model_name=model,
                    provider="openrouter",
                    error_message=str(e),
                    duration_ms=duration_ms,
                )

            raise

    async def close(self) -> None:
        """Close API clients and cleanup resources."""
        if self._client:
            await self._client.close()
            self._client = None
        logger.info("LLM service closed")
