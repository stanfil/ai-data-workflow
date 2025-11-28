"""API endpoints for content source management."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..db.database import get_session
from ..models.content_source import ContentSource
from .schemas import ContentSourceCreate, ContentSourceResponse, ContentSourceUpdate

logger = get_logger(__name__)

router = APIRouter()

# Temporary: Use a fixed user ID until authentication is implemented
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.post(
    "/sources",
    response_model=ContentSourceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new content source",
)
async def create_source(
    source_data: ContentSourceCreate,
    session: AsyncSession = Depends(get_session),
) -> ContentSource:
    """Create a new content source for automated collection.

    Args:
        source_data: Content source configuration
        session: Database session

    Returns:
        Created content source

    Example:
        ```json
        {
          "source_type": "rss_feed",
          "url_or_keyword": "https://news.ycombinator.com/rss",
          "display_name": "Hacker News",
          "fetch_frequency_minutes": 60,
          "max_items_per_fetch": 50
        }
        ```
    """
    logger.info(
        "Creating content source",
        source_type=source_data.source_type,
        display_name=source_data.display_name,
    )

    source = ContentSource(
        user_id=TEMP_USER_ID,  # TODO: Replace with authenticated user
        source_type=source_data.source_type,
        url_or_keyword=source_data.url_or_keyword,
        display_name=source_data.display_name,
        fetch_frequency_minutes=source_data.fetch_frequency_minutes,
        max_items_per_fetch=source_data.max_items_per_fetch,
        fetch_config=source_data.fetch_config,
        status="active",
    )

    session.add(source)
    await session.commit()
    await session.refresh(source)

    logger.info("Content source created", source_id=str(source.id))

    return source


@router.get(
    "/sources",
    response_model=list[ContentSourceResponse],
    summary="List all content sources",
)
async def list_sources(
    session: AsyncSession = Depends(get_session),
) -> list[ContentSource]:
    """Get all content sources for the current user.

    Returns:
        List of content sources ordered by creation date (newest first)
    """
    logger.info("Listing content sources")

    query = (
        select(ContentSource)
        .where(ContentSource.user_id == TEMP_USER_ID)  # TODO: Use authenticated user
        .order_by(ContentSource.created_at.desc())
    )

    result = await session.execute(query)
    sources = list(result.scalars().all())

    logger.info("Content sources retrieved", count=len(sources))

    return sources


@router.get(
    "/sources/{source_id}",
    response_model=ContentSourceResponse,
    summary="Get a content source by ID",
)
async def get_source(
    source_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> ContentSource:
    """Get a specific content source by ID.

    Args:
        source_id: Content source UUID
        session: Database session

    Returns:
        Content source details

    Raises:
        HTTPException: 404 if source not found
    """
    query = select(ContentSource).where(
        ContentSource.id == source_id,
        ContentSource.user_id == TEMP_USER_ID,  # TODO: Use authenticated user
    )

    result = await session.execute(query)
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Content source {source_id} not found",
        )

    return source


@router.patch(
    "/sources/{source_id}",
    response_model=ContentSourceResponse,
    summary="Update a content source",
)
async def update_source(
    source_id: UUID,
    source_data: ContentSourceUpdate,
    session: AsyncSession = Depends(get_session),
) -> ContentSource:
    """Update a content source configuration.

    Args:
        source_id: Content source UUID
        source_data: Fields to update
        session: Database session

    Returns:
        Updated content source

    Raises:
        HTTPException: 404 if source not found
    """
    logger.info("Updating content source", source_id=str(source_id))

    # Fetch source
    query = select(ContentSource).where(
        ContentSource.id == source_id,
        ContentSource.user_id == TEMP_USER_ID,  # TODO: Use authenticated user
    )
    result = await session.execute(query)
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Content source {source_id} not found",
        )

    # Update fields
    update_data = source_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(source, field, value)

    await session.commit()
    await session.refresh(source)

    logger.info("Content source updated", source_id=str(source.id))

    return source


@router.delete(
    "/sources/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a content source",
)
async def delete_source(
    source_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> None:
    """Delete a content source.

    Args:
        source_id: Content source UUID
        session: Database session

    Raises:
        HTTPException: 404 if source not found
    """
    logger.info("Deleting content source", source_id=str(source_id))

    query = select(ContentSource).where(
        ContentSource.id == source_id,
        ContentSource.user_id == TEMP_USER_ID,  # TODO: Use authenticated user
    )
    result = await session.execute(query)
    source = result.scalar_one_or_none()

    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Content source {source_id} not found",
        )

    await session.delete(source)
    await session.commit()

    logger.info("Content source deleted", source_id=str(source_id))
