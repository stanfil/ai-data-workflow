"""DraftResource join table for many-to-many relationship."""

from typing import TYPE_CHECKING
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db.database import Base

if TYPE_CHECKING:
    from .draft import Draft
    from .resource import Resource


class DraftResource(Base):
    """Join table linking drafts to their source resources."""

    __tablename__ = "draft_resources"

    __table_args__ = (
        UniqueConstraint("draft_id", "resource_id", name="uq_draft_resource"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    draft_id: Mapped[UUID] = mapped_column(
        ForeignKey("drafts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    resource_id: Mapped[UUID] = mapped_column(
        ForeignKey("resources.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Preserve selection order for citation purposes
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    draft: Mapped["Draft"] = relationship(back_populates="resource_associations")
    resource: Mapped["Resource"] = relationship(back_populates="draft_associations")

    def __repr__(self) -> str:
        return f"<DraftResource(draft_id={self.draft_id}, resource_id={self.resource_id}, order={self.order_index})>"
