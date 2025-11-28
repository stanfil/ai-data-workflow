"""Platform content API endpoints for multi-platform adaptation."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.database import get_session
from ..models.draft import Draft
from ..models.platform_content import PlatformContent, PlatformType
from ..workflows.adaptation_workflow import AdaptationWorkflow

router = APIRouter(prefix="/platforms", tags=["Platform Content"])


# Request/Response Models
class AdaptDraftRequest(BaseModel):
    """Request to adapt a draft to platforms."""

    platforms: list[str] | None = Field(
        default=None,
        description="List of platforms (twitter, youtube, douyin, xiaohongshu, wechat). Defaults to all.",
    )


class UpdatePlatformContentRequest(BaseModel):
    """Request to update platform content."""

    user_edits: str | None = Field(None, description="User's manual edits")
    is_approved: bool | None = Field(None, description="Approval status")


class PlatformContentResponse(BaseModel):
    """Response for a single platform content."""

    id: UUID
    draft_id: UUID
    platform_type: str
    adapted_content: str
    user_edits: str | None
    final_content: str
    metadata: dict[str, Any]
    is_approved: bool
    compliance_passed: bool | None
    compliance_issues: list[str]
    character_count: int
    created_at: str
    updated_at: str


class AdaptationResultResponse(BaseModel):
    """Response for adaptation operation."""

    draft_id: UUID
    adaptations: list[PlatformContentResponse]
    success_count: int
    total_platforms: int


# Temporary user ID (to be replaced with auth)
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


def _content_to_response(content: PlatformContent) -> PlatformContentResponse:
    """Convert PlatformContent model to response."""
    return PlatformContentResponse(
        id=content.id,
        draft_id=content.draft_id,
        platform_type=content.platform_type.value,
        adapted_content=content.adapted_content,
        user_edits=content.user_edits,
        final_content=content.final_content,
        metadata=content.platform_metadata or {},
        is_approved=content.is_approved,
        compliance_passed=content.compliance_passed,
        compliance_issues=content.compliance_issues or [],
        character_count=content.character_count,
        created_at=content.created_at.isoformat(),
        updated_at=content.updated_at.isoformat(),
    )


@router.post("/drafts/{draft_id}/adapt", response_model=AdaptationResultResponse)
async def adapt_draft(
    draft_id: UUID,
    request: AdaptDraftRequest,
    session: AsyncSession = Depends(get_session),
) -> AdaptationResultResponse:
    """Adapt a finalized draft to multiple platforms.

    Generates platform-specific versions of the draft content using AI.
    The draft must be finalized before adaptation.
    """
    # Parse platform types
    platforms = None
    if request.platforms:
        try:
            platforms = [PlatformType(p.lower()) for p in request.platforms]
        except ValueError as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid platform: {e}. Valid options: twitter, youtube, douyin, xiaohongshu, wechat",
            )

    workflow = AdaptationWorkflow(session)

    try:
        contents = await workflow.adapt_draft(
            draft_id=draft_id,
            user_id=TEMP_USER_ID,
            platforms=platforms,
        )

        return AdaptationResultResponse(
            draft_id=draft_id,
            adaptations=[_content_to_response(c) for c in contents],
            success_count=len(contents),
            total_platforms=len(platforms) if platforms else len(PlatformType),
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Adaptation failed: {str(e)}")
    finally:
        await workflow.close()


@router.get("/drafts/{draft_id}/adaptations", response_model=list[PlatformContentResponse])
async def get_draft_adaptations(
    draft_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> list[PlatformContentResponse]:
    """Get all platform adaptations for a draft."""
    workflow = AdaptationWorkflow(session)

    try:
        contents = await workflow.get_draft_adaptations(draft_id, TEMP_USER_ID)
        return [_content_to_response(c) for c in contents]
    finally:
        await workflow.close()


@router.get("/content/{content_id}", response_model=PlatformContentResponse)
async def get_platform_content(
    content_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PlatformContentResponse:
    """Get a specific platform content by ID."""
    workflow = AdaptationWorkflow(session)

    try:
        content = await workflow.get_platform_content(content_id, TEMP_USER_ID)
        if not content:
            raise HTTPException(status_code=404, detail="Platform content not found")
        return _content_to_response(content)
    finally:
        await workflow.close()


@router.patch("/content/{content_id}", response_model=PlatformContentResponse)
async def update_platform_content(
    content_id: UUID,
    request: UpdatePlatformContentRequest,
    session: AsyncSession = Depends(get_session),
) -> PlatformContentResponse:
    """Update platform content (user edits or approval status)."""
    workflow = AdaptationWorkflow(session)

    try:
        content = await workflow.update_platform_content(
            content_id=content_id,
            user_id=TEMP_USER_ID,
            user_edits=request.user_edits,
            is_approved=request.is_approved,
        )
        return _content_to_response(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await workflow.close()


@router.post("/content/{content_id}/approve", response_model=PlatformContentResponse)
async def approve_platform_content(
    content_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PlatformContentResponse:
    """Approve platform content for publishing."""
    workflow = AdaptationWorkflow(session)

    try:
        content = await workflow.update_platform_content(
            content_id=content_id,
            user_id=TEMP_USER_ID,
            is_approved=True,
        )
        return _content_to_response(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        await workflow.close()


@router.delete("/content/{content_id}")
async def delete_platform_content(
    content_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """Delete a platform content."""
    query = (
        select(PlatformContent)
        .join(Draft)
        .where(
            PlatformContent.id == content_id,
            Draft.user_id == TEMP_USER_ID,
        )
    )
    result = await session.execute(query)
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="Platform content not found")

    await session.delete(content)
    await session.commit()

    return {"status": "deleted", "id": str(content_id)}


@router.get("/types", response_model=list[dict[str, str]])
async def list_platform_types() -> list[dict[str, str]]:
    """List all supported platform types."""
    return [
        {"value": "twitter", "label": "Twitter", "description": "Tweet threads (5-12 tweets)"},
        {"value": "youtube", "label": "YouTube", "description": "Video scripts with timestamps"},
        {"value": "xiaohongshu", "label": "小红书", "description": "Chinese lifestyle posts (500-1000 chars)"},
        {"value": "douyin", "label": "抖音", "description": "Short video scripts (15-60s)"},
        {"value": "wechat", "label": "微信公众号", "description": "Long-form articles (1000-3000 words)"},
    ]
