"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator
from uuid import UUID

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from apscheduler.triggers.cron import CronTrigger

from .config.logging import configure_logging, get_logger
from .config.settings import settings
from .db.database import dispose_engine, get_engine, get_session
from .models.user import User
from .workflows.collection_workflow import CollectionWorkflow
from .workflows.publishing_workflow import PublishingWorkflow

# Configure logging before importing other modules
configure_logging()
logger = get_logger(__name__)

# Global scheduler instance
scheduler: AsyncIOScheduler | None = None

# Default user ID used until authentication is implemented
DEFAULT_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


async def ensure_default_user() -> None:
    """确保默认用户存在于数据库中。"""
    try:
        async for session in get_session():
            # 检查默认用户是否已存在
            query = select(User).where(User.id == DEFAULT_USER_ID)
            result = await session.execute(query)
            existing_user = result.scalar_one_or_none()

            if existing_user:
                logger.info("默认用户已存在", user_id=str(DEFAULT_USER_ID))
                return

            # 创建默认用户
            default_user = User(
                id=DEFAULT_USER_ID,
                email="default@example.com",
                username="default_user",
            )
            session.add(default_user)
            await session.commit()
            logger.info("默认用户已创建", user_id=str(DEFAULT_USER_ID))
    except Exception as e:
        logger.error("创建默认用户失败", error=str(e))
        raise


async def run_scheduled_collection() -> None:
    """Run scheduled content collection for all active sources."""
    logger.info("Starting scheduled content collection")
    try:
        async for session in get_session():
            workflow = CollectionWorkflow(session)
            result = await workflow.run_collection_for_all_users()
            logger.info(
                "Scheduled collection complete",
                total_sources=result.get("total_sources", 0),
                new_resources=result.get("new_resources", 0),
            )
    except Exception as e:
        logger.error("Scheduled collection failed", error=str(e))


async def run_scheduled_publishing() -> None:
    """Publish all due posts."""
    logger.info("Starting scheduled publishing check")
    try:
        async for session in get_session():
            workflow = PublishingWorkflow(session)
            result = await workflow.publish_due_posts()
            logger.info(
                "Scheduled publishing complete",
                total=result.get("total", 0),
                published=result.get("published", 0),
                failed=result.get("failed", 0),
            )
            await workflow.close()
    except Exception as e:
        logger.error("Scheduled publishing failed", error=str(e))


async def run_metrics_collection() -> None:
    """Collect engagement metrics for published posts older than 24h."""
    logger.info("Starting metrics collection")
    try:
        async for session in get_session():
            workflow = PublishingWorkflow(session)
            result = await workflow.collect_metrics(hours_old=24)
            logger.info(
                "Metrics collection complete",
                total=result.get("total", 0),
                updated=result.get("updated", 0),
            )
            await workflow.close()
    except Exception as e:
        logger.error("Metrics collection failed", error=str(e))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager for startup and shutdown events.

    Args:
        app: FastAPI application instance

    Yields:
        None during application runtime
    """
    global scheduler

    # Startup
    logger.info(
        "Starting AI Content Workflow API",
        environment=settings.environment,
        version="0.1.0",
    )

    # Initialize database engine
    engine = get_engine()
    logger.info("Database engine initialized", echo=settings.is_development)

    # Ensure default user exists
    await ensure_default_user()

    # Initialize and start APScheduler
    scheduler = AsyncIOScheduler()

    # Content collection job (hourly by default)
    scheduler.add_job(
        run_scheduled_collection,
        trigger=IntervalTrigger(minutes=settings.default_fetch_frequency_minutes),
        id="collection_job",
        name="Scheduled Content Collection",
        replace_existing=True,
    )

    # Publishing job (every minute to check for due posts)
    scheduler.add_job(
        run_scheduled_publishing,
        trigger=IntervalTrigger(minutes=1),
        id="publishing_job",
        name="Scheduled Publishing",
        replace_existing=True,
    )

    # Metrics collection job (daily at 2 AM UTC)
    scheduler.add_job(
        run_metrics_collection,
        trigger=CronTrigger(hour=2, minute=0),
        id="metrics_job",
        name="Daily Metrics Collection",
        replace_existing=True,
    )

    scheduler.start()
    logger.info(
        "APScheduler started",
        collection_frequency_minutes=settings.default_fetch_frequency_minutes,
        publishing_frequency_minutes=1,
        metrics_collection="daily at 2 AM UTC",
    )

    yield

    # Shutdown
    logger.info("Shutting down AI Content Workflow API")

    # Stop scheduler
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("APScheduler stopped")

    await dispose_engine()
    logger.info("Database connections closed")


# Create FastAPI application
app = FastAPI(
    title="AI-Driven Content Creation Workflow",
    description=(
        "Backend API for automated content collection, AI-powered curation, "
        "draft generation, and multi-platform publishing."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",  # Vite dev server
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    """Health check endpoint.

    Returns:
        Status information about the API
    """
    return {
        "status": "healthy",
        "environment": settings.environment,
        "version": "0.1.0",
    }


@app.get("/", tags=["System"])
async def root() -> dict[str, str]:
    """Root endpoint with API information.

    Returns:
        Welcome message and links to documentation
    """
    return {
        "message": "AI-Driven Content Creation Workflow API",
        "version": "0.1.0",
        "docs": "/docs",
        "health": "/health",
    }


# Import and include API routers
from .api import analytics, collection, drafts, platforms, publishing, resources, sources

app.include_router(sources.router, prefix="/api/v1", tags=["Content Sources"])
app.include_router(resources.router, prefix="/api/v1", tags=["Resources"])
app.include_router(collection.router, prefix="/api/v1", tags=["Collection"])
app.include_router(drafts.router, prefix="/api/v1", tags=["Drafts"])
app.include_router(platforms.router, prefix="/api/v1", tags=["Platform Content"])
app.include_router(publishing.router, prefix="/api/v1", tags=["Publishing"])
app.include_router(analytics.router, prefix="/api/v1", tags=["Analytics"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.is_development,
        log_level=settings.log_level.lower(),
    )
