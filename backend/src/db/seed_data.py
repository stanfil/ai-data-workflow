"""Seed database with initial test data."""

import asyncio
from uuid import UUID

from sqlalchemy import select

from ..config.logging import configure_logging, get_logger
from ..db.database import get_db_session
from ..models.user import User
from ..models.user_preferences import UserPreferences

configure_logging()
logger = get_logger(__name__)

# Fixed test user ID
TEST_USER_ID = UUID("00000000-0000-0000-0000-000000000001")


async def seed_database():
    """Seed database with test user and preferences."""
    logger.info("Starting database seeding")

    async with get_db_session() as session:
        # Check if test user already exists
        query = select(User).where(User.id == TEST_USER_ID)
        result = await session.execute(query)
        existing_user = result.scalar_one_or_none()

        if existing_user:
            logger.info("Test user already exists", user_id=str(TEST_USER_ID))
            return

        # Create test user
        user = User(
            id=TEST_USER_ID,
            email="test@example.com",
            username="testuser",
        )
        session.add(user)

        # Create user preferences
        preferences = UserPreferences(
            user_id=TEST_USER_ID,
            preferred_topics=["AI", "Technology", "Productivity", "Software Engineering"],
            tone_style="professional",
            target_audience="Tech professionals and content creators",
            max_tokens_per_draft=2000,
            platform_configs={
                "twitter": {"max_length": 280, "use_hashtags": True},
                "youtube": {"target_duration": "10-15min"},
            },
        )
        session.add(preferences)

        await session.commit()

        logger.info(
            "Test user created successfully",
            user_id=str(TEST_USER_ID),
            email=user.email,
        )

        print("\n" + "=" * 60)
        print("✅ Database seeded successfully!")
        print("=" * 60)
        print(f"Test User ID: {TEST_USER_ID}")
        print(f"Email: {user.email}")
        print(f"Username: {user.username}")
        print(f"Preferred Topics: {', '.join(preferences.preferred_topics)}")
        print("=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(seed_database())
