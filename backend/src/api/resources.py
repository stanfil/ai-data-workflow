"""API endpoints for resource management."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..db.database import get_session
from ..models.resource import Resource
from .schemas import (
    ResourceFilterParams,
    ResourceListResponse,
    ResourceResponse,
    ResourceUpdateStatus,
)

logger = get_logger(__name__)

router = APIRouter()

# Temporary: Use a fixed user ID until authentication is implemented
TEMP_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


@router.get(
    "/resources",
    response_model=ResourceListResponse,
    summary="List resources with filtering and pagination",
)
async def list_resources(
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    status: str | None = Query(default=None, description="Filter by status"),
    min_score: float | None = Query(default=None, ge=0, le=100, description="Minimum score"),
    source_id: UUID | None = Query(default=None, description="Filter by source ID"),
    exclude_duplicates: bool = Query(default=True, description="Exclude duplicates"),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List resources with filtering and pagination.

    Args:
        page: Page number (1-indexed)
        page_size: Number of items per page
        status: Filter by status (new, curated, selected, rejected, archived)
        min_score: Minimum relevance score
        source_id: Filter by content source
        exclude_duplicates: Whether to exclude duplicate resources
        session: Database session

    Returns:
        Paginated list of resources with metadata
    """
    logger.info(
        "Listing resources",
        page=page,
        page_size=page_size,
        status=status,
        min_score=min_score,
    )

    # Build query
    query = select(Resource).where(Resource.user_id == TEMP_USER_ID)

    # Apply filters
    if status:
        query = query.where(Resource.status == status)

    if min_score is not None:
        query = query.where(Resource.relevance_score >= min_score)

    if source_id:
        query = query.where(Resource.source_id == source_id)

    if exclude_duplicates:
        query = query.where(Resource.is_duplicate == False)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar_one()

    # Apply pagination and ordering
    query = query.order_by(Resource.collected_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    # Execute query
    result = await session.execute(query)
    resources = list(result.scalars().all())

    logger.info("Resources retrieved", count=len(resources), total=total)

    return {
        "resources": resources,
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_next": (page * page_size) < total,
    }


@router.get(
    "/resources/{resource_id}",
    response_model=ResourceResponse,
    summary="Get a resource by ID",
)
async def get_resource(
    resource_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> Resource:
    """Get a specific resource by ID.

    Args:
        resource_id: Resource UUID
        session: Database session

    Returns:
        Resource details

    Raises:
        HTTPException: 404 if resource not found
    """
    query = select(Resource).where(
        Resource.id == resource_id,
        Resource.user_id == TEMP_USER_ID,
    )

    result = await session.execute(query)
    resource = result.scalar_one_or_none()

    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource {resource_id} not found",
        )

    return resource


@router.patch(
    "/resources/{resource_id}/status",
    response_model=ResourceResponse,
    summary="Update resource status",
)
async def update_resource_status(
    resource_id: UUID,
    status_data: ResourceUpdateStatus,
    session: AsyncSession = Depends(get_session),
) -> Resource:
    """Update the curation status of a resource.

    Args:
        resource_id: Resource UUID
        status_data: New status
        session: Database session

    Returns:
        Updated resource

    Raises:
        HTTPException: 404 if resource not found
    """
    logger.info(
        "Updating resource status",
        resource_id=str(resource_id),
        new_status=status_data.status,
    )

    query = select(Resource).where(
        Resource.id == resource_id,
        Resource.user_id == TEMP_USER_ID,
    )

    result = await session.execute(query)
    resource = result.scalar_one_or_none()

    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource {resource_id} not found",
        )

    resource.status = status_data.status
    await session.commit()
    await session.refresh(resource)

    logger.info("Resource status updated", resource_id=str(resource_id))

    return resource


@router.delete(
    "/resources/{resource_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a resource",
)
async def delete_resource(
    resource_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> None:
    """Delete a resource.

    Args:
        resource_id: Resource UUID
        session: Database session

    Raises:
        HTTPException: 404 if resource not found
    """
    logger.info("Deleting resource", resource_id=str(resource_id))

    query = select(Resource).where(
        Resource.id == resource_id,
        Resource.user_id == TEMP_USER_ID,
    )

    result = await session.execute(query)
    resource = result.scalar_one_or_none()

    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Resource {resource_id} not found",
        )

    await session.delete(resource)
    await session.commit()

    logger.info("Resource deleted", resource_id=str(resource_id))
