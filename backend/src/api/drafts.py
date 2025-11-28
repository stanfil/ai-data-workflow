"""Draft API endpoints for content creation."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..db.database import get_session
from ..models.draft import Draft, DraftStatus
from ..models.draft_resource import DraftResource
from ..workflows.drafting_workflow import DraftingWorkflow

router = APIRouter(prefix="/drafts", tags=["Drafts"])


# Request/Response Models
class CreateDraftRequest(BaseModel):
    """Request to create a new draft."""

    resource_ids: list[UUID] = Field(..., min_length=1, max_length=10)
    topic: str = Field(..., min_length=1, max_length=200)
    angle: str = Field(..., min_length=1, max_length=500)
    target_length: int = Field(default=1200, ge=800, le=3000)


class RefineDraftRequest(BaseModel):
    """Request to refine an existing draft."""

    feedback: str = Field(..., min_length=1, max_length=2000)


class UpdateDraftRequest(BaseModel):
    """Request to update draft content."""

    title: str | None = Field(None, min_length=1, max_length=500)
    body: str | None = Field(None, min_length=1)
    topic: str | None = Field(None, min_length=1, max_length=200)
    angle: str | None = Field(None, min_length=1, max_length=500)


class ResourceSummary(BaseModel):
    """Summary of a resource associated with a draft."""

    id: UUID
    title: str
    url: str
    ai_summary: str | None


class FeedbackEntry(BaseModel):
    """A feedback entry in draft history."""

    version: int
    feedback: str
    timestamp: str


class DraftResponse(BaseModel):
    """Response for a single draft."""

    id: UUID
    user_id: UUID
    title: str
    body: str
    topic: str | None
    angle: str | None
    status: str
    version: int
    word_count: int
    feedback_history: list[FeedbackEntry]
    resources: list[ResourceSummary]
    created_at: str
    updated_at: str
    finalized_at: str | None


class DraftListResponse(BaseModel):
    """Response for listing drafts."""

    drafts: list[DraftResponse]
    total: int
    page: int
    page_size: int
    has_next: bool


# Temporary user ID (to be replaced with auth)
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


def _draft_to_response(draft: Draft) -> DraftResponse:
    """Convert Draft model to response."""
    resources = []
    if hasattr(draft, "resource_associations"):
        for assoc in sorted(draft.resource_associations, key=lambda x: x.order_index):
            resource = assoc.resource
            resources.append(
                ResourceSummary(
                    id=resource.id,
                    title=resource.title,
                    url=resource.url,
                    ai_summary=resource.ai_summary,
                )
            )

    feedback_history = [
        FeedbackEntry(**entry) for entry in (draft.feedback_history or [])
    ]

    return DraftResponse(
        id=draft.id,
        user_id=draft.user_id,
        title=draft.title,
        body=draft.body,
        topic=draft.topic,
        angle=draft.angle,
        status=draft.status.value,
        version=draft.version,
        word_count=draft.word_count,
        feedback_history=feedback_history,
        resources=resources,
        created_at=draft.created_at.isoformat(),
        updated_at=draft.updated_at.isoformat(),
        finalized_at=draft.finalized_at.isoformat() if draft.finalized_at else None,
    )


@router.post("", response_model=DraftResponse)
async def create_draft(
    request: CreateDraftRequest,
    session: AsyncSession = Depends(get_session),
) -> DraftResponse:
    """Create a new draft from selected resources.

    Generates an AI-powered draft using Claude 3.5 Sonnet based on
    the selected resources, topic, and angle.
    """
    workflow = DraftingWorkflow(session)

    try:
        draft = await workflow.create_draft(
            user_id=TEMP_USER_ID,
            resource_ids=request.resource_ids,
            topic=request.topic,
            angle=request.angle,
            target_length=request.target_length,
        )

        # Reload with resources
        draft = await workflow.get_draft_with_resources(draft.id, TEMP_USER_ID)
        return _draft_to_response(draft)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Draft creation failed: {str(e)}")
    finally:
        await workflow.close()


@router.get("", response_model=DraftListResponse)
async def list_drafts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> DraftListResponse:
    """List all drafts for the current user."""
    # Build base query
    query = select(Draft).where(Draft.user_id == TEMP_USER_ID)

    # Apply status filter
    if status:
        try:
            status_enum = DraftStatus(status)
            query = query.where(Draft.status == status_enum)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar() or 0

    # Apply pagination and ordering
    query = (
        query.options(selectinload(Draft.resource_associations).selectinload(DraftResource.resource))
        .order_by(Draft.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    result = await session.execute(query)
    drafts = list(result.scalars().all())

    return DraftListResponse(
        drafts=[_draft_to_response(d) for d in drafts],
        total=total,
        page=page,
        page_size=page_size,
        has_next=(page * page_size) < total,
    )


@router.get("/{draft_id}", response_model=DraftResponse)
async def get_draft(
    draft_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> DraftResponse:
    """Get a specific draft by ID."""
    query = (
        select(Draft)
        .options(selectinload(Draft.resource_associations).selectinload(DraftResource.resource))
        .where(Draft.id == draft_id, Draft.user_id == TEMP_USER_ID)
    )
    result = await session.execute(query)
    draft = result.scalar_one_or_none()

    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    return _draft_to_response(draft)


@router.patch("/{draft_id}", response_model=DraftResponse)
async def update_draft(
    draft_id: UUID,
    request: UpdateDraftRequest,
    session: AsyncSession = Depends(get_session),
) -> DraftResponse:
    """Update draft content manually."""
    query = (
        select(Draft)
        .options(selectinload(Draft.resource_associations).selectinload(DraftResource.resource))
        .where(Draft.id == draft_id, Draft.user_id == TEMP_USER_ID)
    )
    result = await session.execute(query)
    draft = result.scalar_one_or_none()

    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    if draft.status == DraftStatus.FINALIZED:
        raise HTTPException(status_code=400, detail="Cannot update a finalized draft")

    # Apply updates
    if request.title is not None:
        draft.title = request.title
    if request.body is not None:
        draft.body = request.body
        draft.word_count = len(request.body.split())
    if request.topic is not None:
        draft.topic = request.topic
    if request.angle is not None:
        draft.angle = request.angle

    await session.commit()
    await session.refresh(draft)

    return _draft_to_response(draft)


@router.post("/{draft_id}/refine", response_model=DraftResponse)
async def refine_draft(
    draft_id: UUID,
    request: RefineDraftRequest,
    session: AsyncSession = Depends(get_session),
) -> DraftResponse:
    """Refine a draft based on feedback.

    Uses AI to regenerate the draft incorporating the provided feedback.
    Maximum 5 refinement iterations allowed.
    """
    workflow = DraftingWorkflow(session)

    try:
        draft = await workflow.refine_draft(
            draft_id=draft_id,
            user_id=TEMP_USER_ID,
            feedback=request.feedback,
        )

        # Reload with resources
        draft = await workflow.get_draft_with_resources(draft.id, TEMP_USER_ID)
        return _draft_to_response(draft)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Draft refinement failed: {str(e)}")
    finally:
        await workflow.close()


@router.post("/{draft_id}/finalize", response_model=DraftResponse)
async def finalize_draft(
    draft_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> DraftResponse:
    """Finalize a draft, marking it ready for platform adaptation."""
    workflow = DraftingWorkflow(session)

    try:
        draft = await workflow.finalize_draft(
            draft_id=draft_id,
            user_id=TEMP_USER_ID,
        )

        # Reload with resources
        draft = await workflow.get_draft_with_resources(draft.id, TEMP_USER_ID)
        return _draft_to_response(draft)

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Draft finalization failed: {str(e)}")
    finally:
        await workflow.close()


@router.delete("/{draft_id}")
async def delete_draft(
    draft_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """Delete a draft."""
    query = select(Draft).where(Draft.id == draft_id, Draft.user_id == TEMP_USER_ID)
    result = await session.execute(query)
    draft = result.scalar_one_or_none()

    if not draft:
        raise HTTPException(status_code=404, detail="Draft not found")

    await session.delete(draft)
    await session.commit()

    return {"status": "deleted", "id": str(draft_id)}
