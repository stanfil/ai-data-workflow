"""Drafting workflow for AI-assisted content creation."""

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..agents.draft_agent import DraftAgent
from ..config.logging import get_logger
from ..models.draft import Draft, DraftStatus
from ..models.draft_resource import DraftResource
from ..models.resource import Resource
from ..services.cost_tracker import CostTracker

logger = get_logger(__name__)

# Maximum refinement iterations
MAX_ITERATIONS = 5


class DraftingWorkflow:
    """Orchestrates the draft creation and refinement workflow."""

    def __init__(self, session: AsyncSession):
        """Initialize drafting workflow.

        Args:
            session: Database session
        """
        self.session = session
        self.cost_tracker = CostTracker(session)
        self.draft_agent = DraftAgent(cost_tracker=self.cost_tracker)

    async def create_draft(
        self,
        user_id: UUID,
        resource_ids: list[UUID],
        topic: str,
        angle: str,
        target_length: int = 1200,
    ) -> Draft:
        """Create a new draft from selected resources.

        Workflow steps:
        1. Load selected resources
        2. Generate initial draft
        3. Run quality check
        4. Store draft with metadata

        Args:
            user_id: User ID
            resource_ids: List of resource IDs to use
            topic: Main topic for the draft
            angle: Perspective/angle to take
            target_length: Target word count

        Returns:
            Created Draft object
        """
        logger.info(
            "Starting draft creation",
            user_id=str(user_id),
            resource_count=len(resource_ids),
            topic=topic,
        )

        # Step 1: Load resources
        query = select(Resource).where(
            Resource.id.in_(resource_ids),
            Resource.user_id == user_id,
        )
        result = await self.session.execute(query)
        resources = list(result.scalars().all())

        if not resources:
            raise ValueError("No valid resources found")

        logger.info("Loaded resources", count=len(resources))

        # Step 2: Generate draft
        draft_result = await self.draft_agent.generate_draft(
            resources=resources,
            topic=topic,
            angle=angle,
            target_length=target_length,
        )

        # Step 3: Quality check
        quality = await self.draft_agent.check_quality(
            body=draft_result["body"],
            min_words=500,
            max_words=3000,
        )

        # Step 4: Create and store draft
        draft = Draft(
            user_id=user_id,
            title=draft_result["title"],
            body=draft_result["body"],
            topic=topic,
            angle=angle,
            word_count=draft_result["word_count"],
            version=1,
            status=DraftStatus.IN_PROGRESS,
        )

        self.session.add(draft)
        await self.session.flush()  # Get draft ID

        # Create resource associations
        for idx, resource in enumerate(resources):
            assoc = DraftResource(
                draft_id=draft.id,
                resource_id=resource.id,
                order_index=idx,
            )
            self.session.add(assoc)

        await self.session.commit()

        logger.info(
            "Draft created",
            draft_id=str(draft.id),
            title=draft.title[:50],
            word_count=draft.word_count,
            quality_passed=quality["passed"],
        )

        return draft

    async def refine_draft(
        self,
        draft_id: UUID,
        user_id: UUID,
        feedback: str,
    ) -> Draft:
        """Refine an existing draft based on feedback.

        Workflow steps:
        1. Load draft and resources
        2. Check iteration limit
        3. Generate refined version
        4. Run quality check
        5. Update draft with new version

        Args:
            draft_id: Draft ID to refine
            user_id: User ID (for authorization)
            feedback: User feedback for refinement

        Returns:
            Updated Draft object
        """
        logger.info(
            "Starting draft refinement",
            draft_id=str(draft_id),
            feedback_length=len(feedback),
        )

        # Step 1: Load draft with resources
        query = (
            select(Draft)
            .options(selectinload(Draft.resource_associations).selectinload(DraftResource.resource))
            .where(Draft.id == draft_id, Draft.user_id == user_id)
        )
        result = await self.session.execute(query)
        draft = result.scalar_one_or_none()

        if not draft:
            raise ValueError("Draft not found")

        if draft.status == DraftStatus.FINALIZED:
            raise ValueError("Cannot refine a finalized draft")

        # Step 2: Check iteration limit
        if draft.version >= MAX_ITERATIONS:
            logger.warning(
                "Max iterations reached",
                draft_id=str(draft_id),
                version=draft.version,
            )
            raise ValueError(f"Maximum refinement iterations ({MAX_ITERATIONS}) reached")

        # Get resources for context
        resources = [assoc.resource for assoc in draft.resource_associations]

        # Step 3: Generate refined version
        refined = await self.draft_agent.refine_draft(
            current_body=draft.body,
            feedback=feedback,
            resources=resources,
        )

        # Step 4: Quality check
        quality = await self.draft_agent.check_quality(
            body=refined["body"],
            min_words=500,
            max_words=3000,
        )

        # Step 5: Update draft
        draft.add_feedback(feedback)
        draft.title = refined["title"]
        draft.body = refined["body"]
        draft.word_count = refined["word_count"]
        draft.version += 1
        draft.updated_at = datetime.utcnow()

        await self.session.commit()

        logger.info(
            "Draft refined",
            draft_id=str(draft_id),
            version=draft.version,
            word_count=draft.word_count,
            quality_passed=quality["passed"],
        )

        return draft

    async def finalize_draft(
        self,
        draft_id: UUID,
        user_id: UUID,
    ) -> Draft:
        """Finalize a draft, marking it ready for platform adaptation.

        Args:
            draft_id: Draft ID to finalize
            user_id: User ID (for authorization)

        Returns:
            Updated Draft object
        """
        logger.info("Finalizing draft", draft_id=str(draft_id))

        query = select(Draft).where(Draft.id == draft_id, Draft.user_id == user_id)
        result = await self.session.execute(query)
        draft = result.scalar_one_or_none()

        if not draft:
            raise ValueError("Draft not found")

        if draft.status == DraftStatus.FINALIZED:
            raise ValueError("Draft is already finalized")

        # Run final quality check
        quality = await self.draft_agent.check_quality(draft.body)

        if not quality["passed"]:
            logger.warning(
                "Finalizing draft with quality issues",
                draft_id=str(draft_id),
                issues=quality["issues"],
            )

        draft.finalize()
        await self.session.commit()

        logger.info(
            "Draft finalized",
            draft_id=str(draft_id),
            word_count=draft.word_count,
        )

        return draft

    async def get_draft_with_resources(
        self,
        draft_id: UUID,
        user_id: UUID,
    ) -> Draft | None:
        """Get a draft with its associated resources.

        Args:
            draft_id: Draft ID
            user_id: User ID (for authorization)

        Returns:
            Draft with resources loaded, or None if not found
        """
        query = (
            select(Draft)
            .options(selectinload(Draft.resource_associations).selectinload(DraftResource.resource))
            .where(Draft.id == draft_id, Draft.user_id == user_id)
        )
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def close(self) -> None:
        """Close the workflow and release resources."""
        await self.draft_agent.close()
        logger.info("Drafting workflow closed")
