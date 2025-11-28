"""Curator agent for AI-powered content relevance scoring and summarization."""

from pathlib import Path
from typing import Any

from ..config.logging import get_logger
from ..services.cost_tracker import CostTracker
from ..services.llm_service import LLMService

logger = get_logger(__name__)

# Load prompt templates
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"


def _load_prompt(name: str) -> str:
    """Load a prompt template from file."""
    prompt_path = PROMPTS_DIR / f"{name}.txt"
    if prompt_path.exists():
        return prompt_path.read_text()
    raise FileNotFoundError(f"Prompt template not found: {name}.txt")


class CuratorAgent:
    """Agent for curating content with AI-generated summaries and relevance scores."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize curator agent.

        Args:
            cost_tracker: Optional cost tracker for logging AI operations
        """
        self.cost_tracker = cost_tracker
        self.llm_service = LLMService(cost_tracker=cost_tracker)
        self._summarization_prompt = _load_prompt("summarization")
        self._scoring_prompt = _load_prompt("relevance_scoring")

    async def generate_summary(self, content: str) -> str:
        """Generate a 2-3 sentence summary of content.

        Args:
            content: Text content to summarize

        Returns:
            AI-generated summary
        """
        logger.info("Generating summary", content_length=len(content))

        try:
            summary = await self.llm_service.generate_summary(
                content=content,
                max_tokens=150,
            )
            logger.info("Summary generated", summary_length=len(summary))
            return summary
        except Exception as e:
            logger.error("Summary generation failed", error=str(e))
            raise

    async def score_relevance(
        self,
        content: str,
        user_topics: list[str],
    ) -> float:
        """Score content relevance to user topics on a 0-100 scale.

        Args:
            content: Text content to score
            user_topics: List of user's preferred topics

        Returns:
            Relevance score from 0-100
        """
        logger.info(
            "Scoring relevance",
            content_length=len(content),
            topics=user_topics,
        )

        try:
            score = await self.llm_service.score_relevance(
                content=content,
                user_topics=user_topics,
            )
            logger.info("Relevance scored", score=score)
            return score
        except Exception as e:
            logger.error("Relevance scoring failed", error=str(e))
            raise

    async def curate_content(
        self,
        content: str,
        user_topics: list[str],
    ) -> dict[str, Any]:
        """Full curation: generate summary and score relevance.

        Args:
            content: Text content to curate
            user_topics: List of user's preferred topics

        Returns:
            Dict with 'summary' and 'relevance_score' keys
        """
        logger.info("Starting full content curation")

        summary = await self.generate_summary(content)
        score = await self.score_relevance(content, user_topics)

        result = {
            "summary": summary,
            "relevance_score": score,
        }

        logger.info(
            "Content curation complete",
            relevance_score=score,
            summary_length=len(summary),
        )

        return result

    async def close(self) -> None:
        """Close the agent and release resources."""
        await self.llm_service.close()
        logger.info("Curator agent closed")
