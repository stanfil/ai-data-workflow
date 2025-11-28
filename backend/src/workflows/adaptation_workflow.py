"""Adaptation workflow for platform-specific content generation."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..agents.adaptation_agent import AdaptationAgent
from ..config.logging import get_logger
from ..models.draft import Draft, DraftStatus
from ..models.platform_content import PlatformContent, PlatformType
from ..services.cost_tracker import CostTracker

logger = get_logger(__name__)


class AdaptationWorkflow:
    """Orchestrates content adaptation for multiple platforms."""

    def __init__(self, session: AsyncSession):
        """Initialize adaptation workflow.

        Args:
            session: Database session
        """
        self.session = session
        self.cost_tracker = CostTracker(session)
        self.adaptation_agent = AdaptationAgent(cost_tracker=self.cost_tracker)

    async def adapt_draft(
        self,
        draft_id: UUID,
        user_id: UUID,
        platforms: list[PlatformType] | None = None,
    ) -> list[PlatformContent]:
        """Adapt a finalized draft to multiple platforms.

        Args:
            draft_id: Draft ID to adapt
            user_id: User ID (for authorization)
            platforms: List of platforms (defaults to all)

        Returns:
            List of created PlatformContent objects
        """
        if platforms is None:
            platforms = list(PlatformType)

        logger.info(
            "Starting draft adaptation",
            draft_id=str(draft_id),
            platforms=[p.value for p in platforms],
        )

        # Load draft
        query = select(Draft).where(Draft.id == draft_id, Draft.user_id == user_id)
        result = await self.session.execute(query)
        draft = result.scalar_one_or_none()

        if not draft:
            raise ValueError("Draft not found")

        if draft.status != DraftStatus.FINALIZED:
            raise ValueError("Draft must be finalized before adaptation")

        # Adapt for each platform
        created_contents = []
        for platform in platforms:
            try:
                # Check if adaptation already exists
                existing_query = select(PlatformContent).where(
                    PlatformContent.draft_id == draft_id,
                    PlatformContent.platform_type == platform,
                )
                existing_result = await self.session.execute(existing_query)
                existing = existing_result.scalar_one_or_none()

                if existing:
                    logger.info(
                        "Adaptation already exists, updating",
                        platform=platform.value,
                        content_id=str(existing.id),
                    )
                    # Update existing
                    adaptation = await self.adaptation_agent.adapt_content(
                        title=draft.title,
                        body=draft.body,
                        platform=platform,
                    )
                    compliance = await self.adaptation_agent.check_compliance(
                        content=adaptation["content"],
                        platform=platform,
                    )

                    existing.adapted_content = adaptation["content"]
                    existing.platform_metadata = adaptation["metadata"]
                    existing.compliance_passed = compliance["passed"]
                    existing.compliance_issues = compliance.get("issues", [])
                    existing.user_edits = None  # Reset user edits on re-adaptation
                    existing.is_approved = False  # Reset approval

                    created_contents.append(existing)
                else:
                    # Create new adaptation
                    adaptation = await self.adaptation_agent.adapt_content(
                        title=draft.title,
                        body=draft.body,
                        platform=platform,
                    )
                    compliance = await self.adaptation_agent.check_compliance(
                        content=adaptation["content"],
                        platform=platform,
                    )

                    platform_content = PlatformContent(
                        draft_id=draft_id,
                        platform_type=platform,
                        adapted_content=adaptation["content"],
                        platform_metadata=adaptation["metadata"],
                        compliance_passed=compliance["passed"],
                        compliance_issues=compliance.get("issues", []),
                    )

                    self.session.add(platform_content)
                    created_contents.append(platform_content)

                logger.info(
                    "Platform adaptation complete",
                    platform=platform.value,
                    compliance_passed=compliance["passed"],
                )

            except Exception as e:
                logger.error(
                    "Failed to adapt for platform",
                    platform=platform.value,
                    error=str(e),
                )
                # Continue with other platforms

        await self.session.commit()

        logger.info(
            "Draft adaptation complete",
            draft_id=str(draft_id),
            adapted_count=len(created_contents),
        )

        return created_contents

    async def get_platform_content(
        self,
        content_id: UUID,
        user_id: UUID,
    ) -> PlatformContent | None:
        """Get a platform content by ID.

        Args:
            content_id: Platform content ID
            user_id: User ID (for authorization)

        Returns:
            PlatformContent or None if not found
        """
        query = (
            select(PlatformContent)
            .join(Draft)
            .where(
                PlatformContent.id == content_id,
                Draft.user_id == user_id,
            )
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def update_platform_content(
        self,
        content_id: UUID,
        user_id: UUID,
        user_edits: str | None = None,
        is_approved: bool | None = None,
    ) -> PlatformContent:
        """Update a platform content.

        Args:
            content_id: Platform content ID
            user_id: User ID (for authorization)
            user_edits: Optional user edits to override adapted content
            is_approved: Optional approval status update

        Returns:
            Updated PlatformContent
        """
        content = await self.get_platform_content(content_id, user_id)
        if not content:
            raise ValueError("Platform content not found")

        if user_edits is not None:
            content.user_edits = user_edits
            # Re-run compliance check on edited content
            compliance = await self.adaptation_agent.check_compliance(
                content=user_edits,
                platform=content.platform_type,
            )
            content.compliance_passed = compliance["passed"]
            content.compliance_issues = compliance.get("issues", [])

        if is_approved is not None:
            content.is_approved = is_approved

        await self.session.commit()
        return content

    async def get_draft_adaptations(
        self,
        draft_id: UUID,
        user_id: UUID,
    ) -> list[PlatformContent]:
        """Get all platform adaptations for a draft.

        Args:
            draft_id: Draft ID
            user_id: User ID (for authorization)

        Returns:
            List of PlatformContent objects
        """
        query = (
            select(PlatformContent)
            .join(Draft)
            .where(
                PlatformContent.draft_id == draft_id,
                Draft.user_id == user_id,
            )
            .order_by(PlatformContent.platform_type)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def close(self) -> None:
        """Close the workflow and release resources."""
        await self.adaptation_agent.close()
        logger.info("Adaptation workflow closed")
