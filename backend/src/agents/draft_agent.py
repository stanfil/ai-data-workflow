"""Draft agent for AI-powered content generation."""

from pathlib import Path
from typing import Any

from ..config.logging import get_logger
from ..config.settings import settings
from ..models.resource import Resource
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


class DraftAgent:
    """Agent for generating and refining content drafts."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize draft agent.

        Args:
            cost_tracker: Optional cost tracker for logging AI operations
        """
        self.cost_tracker = cost_tracker
        self.llm_service = LLMService(cost_tracker=cost_tracker)
        self._drafting_prompt = _load_prompt("drafting")

    def _format_resources(self, resources: list[Resource]) -> str:
        """Format resources for inclusion in prompt.

        Args:
            resources: List of source resources

        Returns:
            Formatted string with resource summaries
        """
        formatted = []
        for i, resource in enumerate(resources, 1):
            summary = resource.ai_summary or resource.content[:500]
            formatted.append(
                f"[Source {i}] {resource.title}\n"
                f"URL: {resource.url}\n"
                f"Summary: {summary}\n"
            )
        return "\n".join(formatted)

    async def generate_draft(
        self,
        resources: list[Resource],
        topic: str,
        angle: str,
        target_length: int = 1200,
    ) -> dict[str, Any]:
        """Generate a content draft from selected resources.

        Args:
            resources: Source resources to synthesize
            topic: Main topic for the draft
            angle: Perspective/angle to take
            target_length: Target word count (800-3000)

        Returns:
            Dict with 'title', 'body', and 'word_count'
        """
        logger.info(
            "Generating draft",
            topic=topic,
            angle=angle,
            resource_count=len(resources),
            target_length=target_length,
        )

        # Clamp target length
        target_length = max(800, min(3000, target_length))

        # Format resources
        resources_text = self._format_resources(resources)

        # Build prompt
        prompt = self._drafting_prompt.format(
            topic=topic,
            angle=angle,
            target_length=target_length,
            resources=resources_text,
        )

        try:
            # Generate draft using Claude for high-quality output
            draft_text = await self.llm_service.generate_draft(
                prompt=prompt,
                model=settings.default_draft_model,
                max_tokens=4000,
            )

            # Extract title (first line) and body
            lines = draft_text.strip().split("\n", 1)
            title = lines[0].strip().lstrip("#").strip()
            body = lines[1].strip() if len(lines) > 1 else draft_text

            # Count words
            word_count = len(body.split())

            logger.info(
                "Draft generated",
                title=title[:50],
                word_count=word_count,
            )

            return {
                "title": title,
                "body": body,
                "word_count": word_count,
            }

        except Exception as e:
            logger.error("Draft generation failed", error=str(e))
            raise

    async def refine_draft(
        self,
        current_body: str,
        feedback: str,
        resources: list[Resource] | None = None,
    ) -> dict[str, Any]:
        """Refine an existing draft based on feedback.

        Args:
            current_body: Current draft content
            feedback: User feedback for refinement
            resources: Optional resources for additional context

        Returns:
            Dict with 'title', 'body', and 'word_count'
        """
        logger.info(
            "Refining draft",
            feedback_length=len(feedback),
            current_length=len(current_body),
        )

        # Build refinement prompt
        resources_context = ""
        if resources:
            resources_context = f"\n\nOriginal source resources:\n{self._format_resources(resources)}"

        prompt = f"""You are refining an existing content draft based on user feedback.

## Current Draft
{current_body}

## User Feedback
{feedback}
{resources_context}

## Instructions
1. Apply the user's feedback to improve the draft
2. Maintain the overall structure and citations
3. Keep the content coherent and well-organized
4. Preserve good elements while addressing the feedback

Generate the refined draft now:"""

        try:
            refined_text = await self.llm_service.generate_draft(
                prompt=prompt,
                model=settings.default_draft_model,
                max_tokens=4000,
            )

            # Extract title and body
            lines = refined_text.strip().split("\n", 1)
            title = lines[0].strip().lstrip("#").strip()
            body = lines[1].strip() if len(lines) > 1 else refined_text

            word_count = len(body.split())

            logger.info(
                "Draft refined",
                title=title[:50],
                word_count=word_count,
            )

            return {
                "title": title,
                "body": body,
                "word_count": word_count,
            }

        except Exception as e:
            logger.error("Draft refinement failed", error=str(e))
            raise

    async def check_quality(
        self,
        body: str,
        min_words: int = 500,
        max_words: int = 3000,
    ) -> dict[str, Any]:
        """Check draft quality against criteria.

        Args:
            body: Draft body content
            min_words: Minimum word count
            max_words: Maximum word count

        Returns:
            Dict with 'passed', 'issues', and 'suggestions'
        """
        word_count = len(body.split())
        issues = []
        suggestions = []

        # Word count check
        if word_count < min_words:
            issues.append(f"Too short: {word_count} words (minimum {min_words})")
            suggestions.append("Expand on key points with more detail")
        elif word_count > max_words:
            issues.append(f"Too long: {word_count} words (maximum {max_words})")
            suggestions.append("Consider condensing or splitting into multiple pieces")

        # Citation check
        if "[Source" not in body:
            issues.append("Missing citations")
            suggestions.append("Add citations to source materials")

        # Structure check
        if "##" not in body and "\n\n" not in body:
            issues.append("Lacks clear structure")
            suggestions.append("Add subheadings to organize content")

        passed = len(issues) == 0

        logger.info(
            "Quality check complete",
            passed=passed,
            issues_count=len(issues),
            word_count=word_count,
        )

        return {
            "passed": passed,
            "word_count": word_count,
            "issues": issues,
            "suggestions": suggestions,
        }

    async def close(self) -> None:
        """Close the agent and release resources."""
        await self.llm_service.close()
        logger.info("Draft agent closed")
