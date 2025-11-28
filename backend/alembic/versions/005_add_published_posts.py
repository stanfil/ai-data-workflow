"""Add published_posts table.

Revision ID: 005
Revises: 004
Create Date: 2024-01-01 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "005_add_published_posts"
down_revision: Union[str, None] = "004_add_platform_content"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create published_posts table."""
    # Create publish_status enum using raw SQL
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE publishstatus AS ENUM ('scheduled', 'publishing', 'published', 'failed', 'cancelled');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    op.create_table(
        "published_posts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("platform_content_id", sa.UUID(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default="scheduled",
        ),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_retries", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("platform_post_id", sa.String(255), nullable=True),
        sa.Column("platform_post_url", sa.String(1024), nullable=True),
        sa.Column("engagement_metrics", sa.JSON(), nullable=True),
        sa.Column("metrics_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["platform_content_id"],
            ["platform_contents.id"],
            ondelete="CASCADE",
        ),
    )

    # Create indexes
    op.create_index(
        "ix_published_posts_platform_content_id",
        "published_posts",
        ["platform_content_id"],
    )
    op.create_index(
        "ix_published_posts_scheduled_at",
        "published_posts",
        ["scheduled_at"],
    )
    op.create_index(
        "ix_published_posts_status",
        "published_posts",
        ["status"],
    )

    # Convert status column to use enum type
    # First drop default, then convert type, then re-add default
    op.execute("ALTER TABLE published_posts ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TABLE published_posts ALTER COLUMN status TYPE publishstatus USING status::publishstatus")
    op.execute("ALTER TABLE published_posts ALTER COLUMN status SET DEFAULT 'scheduled'::publishstatus")


def downgrade() -> None:
    """Drop published_posts table."""
    op.drop_index("ix_published_posts_status", table_name="published_posts")
    op.drop_index("ix_published_posts_scheduled_at", table_name="published_posts")
    op.drop_index("ix_published_posts_platform_content_id", table_name="published_posts")
    op.drop_table("published_posts")

    # Drop enum
    sa.Enum(name="publishstatus").drop(op.get_bind(), checkfirst=True)
