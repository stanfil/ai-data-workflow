"""API endpoints for triggering content collection."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..db.database import get_session
from ..models.content_source import ContentSource
from ..workflows.collection_workflow import collection_workflow

logger = get_logger(__name__)

router = APIRouter()

# Temporary: Use a fixed user ID until authentication is implemented
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.post(
    "/sources/{source_id}/collect",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger content collection for a source",
)
async def trigger_collection(
    source_id: UUID,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """Trigger content collection for a specific source.

    This endpoint starts the collection workflow in the background:
    1. Fetch content from source
    2. Create resources
    3. Generate embeddings
    4. Check for duplicates
    5. Generate AI summaries and scores

    Args:
        source_id: Content source UUID
        background_tasks: FastAPI background tasks
        session: Database session

    Returns:
        Acceptance message

    Raises:
        HTTPException: 404 if source not found
    """
    logger.info("Collection requested", source_id=str(source_id))

    # Verify source exists and belongs to user
    query = select(ContentSource).where(
        ContentSource.id == source_id,
        ContentSource.user_id == TEMP_USER_ID,
    )
    result = await session.execute(query)
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Content source {source_id} not found",
        )

    # Add collection task to background
    background_tasks.add_task(collection_workflow.run_for_source, source_id)

    logger.info("Collection task queued", source_id=str(source_id))

    return {
        "message": f"Collection started for source {source_id}",
        "source_id": str(source_id),
        "source_name": source.display_name,
        "status": "processing",
    }


@router.post(
    "/collect-all",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger collection for all active sources",
)
async def trigger_collection_all(
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> dict[str, int]:
    """Trigger content collection for all active sources.

    Args:
        background_tasks: FastAPI background tasks
        session: Database session

    Returns:
        Number of sources queued for collection
    """
    logger.info("Collection requested for all sources")

    # Get all active sources for user
    query = select(ContentSource).where(
        ContentSource.user_id == TEMP_USER_ID,
        ContentSource.status == "active",
    )
    result = await session.execute(query)
    sources = list(result.scalars().all())

    # Queue collection for each source
    for source in sources:
        background_tasks.add_task(collection_workflow.run_for_source, source.id)

    logger.info("Collection tasks queued", source_count=len(sources))

    return {
        "message": f"Collection started for {len(sources)} sources",
        "sources_count": len(sources),
    }
