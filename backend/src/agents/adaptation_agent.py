"""Adaptation agent for platform-specific content transformation."""

import json
from pathlib import Path
from typing import Any

from ..config.logging import get_logger
from ..config.settings import settings
from ..models.platform_content import PlatformType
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


# Platform display names
PLATFORM_NAMES = {
    PlatformType.TWITTER: "Twitter",
    PlatformType.YOUTUBE: "YouTube",
    PlatformType.DOUYIN: "抖音 (Douyin)",
    PlatformType.XIAOHONGSHU: "小红书 (Xiaohongshu)",
    PlatformType.WECHAT: "WeChat (微信公众号)",
}


class AdaptationAgent:
    """Agent for adapting content to different social media platforms."""

    def __init__(self, cost_tracker: CostTracker | None = None):
        """Initialize adaptation agent.

        Args:
            cost_tracker: Optional cost tracker for logging AI operations
        """
        self.cost_tracker = cost_tracker
        self.llm_service = LLMService(cost_tracker=cost_tracker)
        self._adaptation_prompt = _load_prompt("platform_adaptation")
        self._compliance_prompt = _load_prompt("compliance_check")

    async def adapt_content(
        self,
        title: str,
        body: str,
        platform: PlatformType,
    ) -> dict[str, Any]:
        """Adapt content for a specific platform.

        Args:
            title: Original content title
            body: Original content body
            platform: Target platform

        Returns:
            Dict with 'content', 'metadata', and platform-specific data
        """
        platform_name = PLATFORM_NAMES.get(platform, platform.value)

        logger.info(
            "Adapting content for platform",
            platform=platform.value,
            title_length=len(title),
            body_length=len(body),
        )

        # Build prompt
        prompt = self._adaptation_prompt.format(
            platform=platform_name,
            title=title,
            body=body,
        )

        try:
            # Generate adapted content
            adapted = await self.llm_service.generate_draft(
                prompt=prompt,
                model=settings.default_draft_model,
                max_tokens=3000,
            )

            # Parse the result based on platform
            result = self._parse_adaptation(adapted, platform)

            logger.info(
                "Content adapted",
                platform=platform.value,
                content_length=len(result["content"]),
            )

            return result

        except Exception as e:
            logger.error("Content adaptation failed", platform=platform.value, error=str(e))
            raise

    def _parse_adaptation(self, adapted: str, platform: PlatformType) -> dict[str, Any]:
        """Parse adapted content and extract metadata.

        Args:
            adapted: Raw adapted content from LLM
            platform: Target platform

        Returns:
            Parsed result with content and metadata
        """
        # Extract hashtags if present
        import re
        hashtags = re.findall(r"#\w+", adapted)

        # Build base result
        result = {
            "content": adapted,
            "metadata": {
                "character_count": len(adapted),
                "word_count": len(adapted.split()),
                "hashtags": list(set(hashtags))[:10],  # Dedupe and limit
            },
        }

        # Platform-specific parsing
        if platform == PlatformType.TWITTER:
            # Count tweets in thread
            tweet_pattern = r"(?:Tweet\s*\d+|\d+/\d+)"
            tweets = re.findall(tweet_pattern, adapted, re.IGNORECASE)
            result["metadata"]["tweet_count"] = max(len(tweets), 1)

        elif platform == PlatformType.YOUTUBE:
            # Extract timestamps
            timestamps = re.findall(r"\d+:\d+(?::\d+)?", adapted)
            result["metadata"]["timestamps"] = timestamps
            # Extract B-roll suggestions
            broll = re.findall(r"\[([^\]]+)\]", adapted)
            result["metadata"]["b_roll_suggestions"] = broll[:10]

        elif platform == PlatformType.XIAOHONGSHU:
            # Count emojis
            emoji_pattern = re.compile(
                "["
                "\U0001F600-\U0001F64F"  # emoticons
                "\U0001F300-\U0001F5FF"  # symbols & pictographs
                "\U0001F680-\U0001F6FF"  # transport & map symbols
                "\U0001F1E0-\U0001F1FF"  # flags
                "\U00002702-\U000027B0"
                "\U000024C2-\U0001F251"
                "]+",
                flags=re.UNICODE,
            )
            emojis = emoji_pattern.findall(adapted)
            result["metadata"]["emoji_count"] = sum(len(e) for e in emojis)

        elif platform == PlatformType.DOUYIN:
            # Extract duration hints
            duration_match = re.search(r"(\d+)\s*(?:秒|seconds?)", adapted, re.IGNORECASE)
            if duration_match:
                result["metadata"]["duration_seconds"] = int(duration_match.group(1))
            else:
                result["metadata"]["duration_seconds"] = 30  # Default

        elif platform == PlatformType.WECHAT:
            # Count sections by headers
            sections = re.findall(r"^#+\s+.+$", adapted, re.MULTILINE)
            result["metadata"]["section_count"] = len(sections)

        return result

    async def check_compliance(
        self,
        content: str,
        platform: PlatformType,
    ) -> dict[str, Any]:
        """Check if content complies with platform guidelines.

        Args:
            content: Adapted content to check
            platform: Target platform

        Returns:
            Dict with 'passed', 'issues', 'suggestions', 'severity'
        """
        platform_name = PLATFORM_NAMES.get(platform, platform.value)

        logger.info(
            "Checking compliance",
            platform=platform.value,
            content_length=len(content),
        )

        # Build prompt
        prompt = self._compliance_prompt.format(
            platform=platform_name,
            content=content,
        )

        try:
            # Get compliance check result
            response = await self.llm_service.generate_draft(
                prompt=prompt,
                model=settings.default_summarization_model,  # Use faster model
                max_tokens=500,
            )

            # Parse JSON response
            try:
                # Extract JSON from response
                import re
                json_match = re.search(r"\{[\s\S]*\}", response)
                if json_match:
                    result = json.loads(json_match.group())
                else:
                    result = {"passed": True, "issues": [], "suggestions": [], "severity": "low"}
            except json.JSONDecodeError:
                logger.warning("Failed to parse compliance response as JSON")
                result = {"passed": True, "issues": [], "suggestions": [], "severity": "low"}

            # Ensure required fields
            result.setdefault("passed", True)
            result.setdefault("issues", [])
            result.setdefault("suggestions", [])
            result.setdefault("severity", "low")

            logger.info(
                "Compliance check complete",
                platform=platform.value,
                passed=result["passed"],
                issues_count=len(result["issues"]),
            )

            return result

        except Exception as e:
            logger.error("Compliance check failed", platform=platform.value, error=str(e))
            # Return safe default on error
            return {
                "passed": False,
                "issues": [f"Compliance check failed: {str(e)}"],
                "suggestions": ["Please review content manually"],
                "severity": "medium",
            }

    async def adapt_for_all_platforms(
        self,
        title: str,
        body: str,
        platforms: list[PlatformType] | None = None,
    ) -> dict[PlatformType, dict[str, Any]]:
        """Adapt content for multiple platforms.

        Args:
            title: Original content title
            body: Original content body
            platforms: List of platforms (defaults to all)

        Returns:
            Dict mapping platform to adaptation result
        """
        if platforms is None:
            platforms = list(PlatformType)

        logger.info("Adapting for all platforms", count=len(platforms))

        results = {}
        for platform in platforms:
            try:
                result = await self.adapt_content(title, body, platform)
                # Also run compliance check
                compliance = await self.check_compliance(result["content"], platform)
                result["compliance"] = compliance
                results[platform] = result
            except Exception as e:
                logger.error("Failed to adapt for platform", platform=platform.value, error=str(e))
                results[platform] = {
                    "content": "",
                    "metadata": {},
                    "error": str(e),
                    "compliance": {"passed": False, "issues": [str(e)]},
                }

        return results

    async def close(self) -> None:
        """Close the agent and release resources."""
        await self.llm_service.close()
        logger.info("Adaptation agent closed")
