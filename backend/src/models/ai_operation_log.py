"""AI operation logging model for cost tracking and monitoring."""

import uuid
from datetime import datetime
from typing import Literal

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ..db.database import Base

OperationType = Literal[
    "embedding",
    "summarization",
    "scoring",
    "drafting",
    "adaptation",
    "image_generation",
]


class AIOperationLog(Base):
    """Log of AI API calls for cost tracking and debugging."""

    __tablename__ = "ai_operation_logs"

    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique log entry identifier",
    )

    # Operation Metadata
    operation_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of AI operation (embedding, summarization, drafting, etc.)",
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="AI model used (e.g., 'gpt-4o-mini', 'claude-3-5-sonnet-20241022')",
    )

    provider: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="AI provider (openai, anthropic, flux)",
    )

    # Token Usage
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of tokens in prompt/input",
    )

    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Number of tokens in completion/output",
    )

    total_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Total tokens consumed (prompt + completion)",
    )

    # Cost Tracking
    cost_usd: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Estimated cost in USD for this operation",
    )

    # Request/Response Details
    request_payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=True,
        comment="Sanitized request payload (sensitive data removed)",
    )

    response_metadata: Mapped[dict] = mapped_column(
        JSONB,
        nullable=True,
        comment="Response metadata (finish_reason, latency, etc.)",
    )

    # Error Tracking
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Error message if operation failed",
    )

    # Timing
    duration_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=True,
        comment="Operation duration in milliseconds",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="Operation timestamp",
    )

    def __repr__(self) -> str:
        return (
            f"<AIOperationLog(operation={self.operation_type}, "
            f"model={self.model_name}, tokens={self.total_tokens}, "
            f"cost=${self.cost_usd:.4f})>"
        )
