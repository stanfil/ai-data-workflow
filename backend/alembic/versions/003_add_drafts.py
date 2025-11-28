"""Add drafts and draft_resources tables.

Revision ID: 003_add_drafts
Revises: bc10f6e84647
Create Date: 2024-11-21

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "003_add_drafts"
down_revision: Union[str, None] = "bc10f6e84647"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create drafts table
    op.create_table(
        "drafts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("topic", sa.String(200), nullable=True),
        sa.Column("angle", sa.String(500), nullable=True),
        sa.Column(
            "status",
            sa.Enum("IN_PROGRESS", "FINALIZED", name="draftstatus"),
            nullable=False,
            server_default="IN_PROGRESS",
        ),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "feedback_history",
            postgresql.JSON(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column(
            "generated_images",
            postgresql.JSON(astext_type=sa.Text()),
            nullable=False,
            server_default="[]",
        ),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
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
        sa.Column("finalized_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_drafts_user_id", "drafts", ["user_id"], unique=False)
    op.create_index(
        "ix_drafts_user_status",
        "drafts",
        ["user_id", "status", "created_at"],
        unique=False,
    )

    # Create draft_resources join table
    op.create_table(
        "draft_resources",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("draft_id", sa.UUID(), nullable=False),
        sa.Column("resource_id", sa.UUID(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(
            ["draft_id"],
            ["drafts.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["resource_id"],
            ["resources.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("draft_id", "resource_id", name="uq_draft_resource"),
    )
    op.create_index("ix_draft_resources_draft_id", "draft_resources", ["draft_id"], unique=False)
    op.create_index("ix_draft_resources_resource_id", "draft_resources", ["resource_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_draft_resources_resource_id", table_name="draft_resources")
    op.drop_index("ix_draft_resources_draft_id", table_name="draft_resources")
    op.drop_table("draft_resources")

    op.drop_index("ix_drafts_user_status", table_name="drafts")
    op.drop_index("ix_drafts_user_id", table_name="drafts")
    op.drop_table("drafts")

    # Drop enum type
    op.execute("DROP TYPE IF EXISTS draftstatus")
