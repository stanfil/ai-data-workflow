"""Add platform_contents table.

Revision ID: 004_add_platform_content
Revises: 003_add_drafts
Create Date: 2024-11-21

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "004_add_platform_content"
down_revision: Union[str, None] = "003_add_drafts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create platform type enum using raw SQL
    op.execute("""
        DO $$ BEGIN
            CREATE TYPE platformtype AS ENUM ('twitter', 'youtube', 'douyin', 'xiaohongshu', 'wechat');
        EXCEPTION
            WHEN duplicate_object THEN null;
        END $$;
    """)

    # Create platform_contents table
    op.create_table(
        "platform_contents",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("draft_id", sa.UUID(), nullable=False),
        sa.Column(
            "platform_type",
            sa.String(20),
            nullable=False,
        ),
        sa.Column("adapted_content", sa.Text(), nullable=False),
        sa.Column(
            "platform_metadata",
            postgresql.JSON(astext_type=sa.Text()),
            nullable=False,
            server_default="{}",
        ),
        sa.Column("user_edits", sa.Text(), nullable=True),
        sa.Column("is_approved", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("compliance_passed", sa.Boolean(), nullable=True),
        sa.Column(
            "compliance_issues",
            postgresql.JSON(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["draft_id"],
            ["drafts.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("draft_id", "platform_type", name="uq_draft_platform"),
    )
    op.create_index("ix_platform_contents_draft_id", "platform_contents", ["draft_id"], unique=False)
    op.create_index(
        "ix_platform_contents_approved",
        "platform_contents",
        ["is_approved", "created_at"],
        unique=False,
    )

    # Convert platform_type column to use enum type
    op.execute("ALTER TABLE platform_contents ALTER COLUMN platform_type TYPE platformtype USING platform_type::platformtype")


def downgrade() -> None:
    op.drop_index("ix_platform_contents_approved", table_name="platform_contents")
    op.drop_index("ix_platform_contents_draft_id", table_name="platform_contents")
    op.drop_table("platform_contents")

    # Drop enum type
    op.execute("DROP TYPE IF EXISTS platformtype")
