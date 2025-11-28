"""Cost tracking service for AI operations logging."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ..config.logging import get_logger
from ..models.ai_operation_log import AIOperationLog

logger = get_logger(__name__)


# Pricing data (as of 2024-11, subject to change)
PRICING = {
    "openai": {
        "text-embedding-ada-002": {
            "input": 0.0001 / 1000,  # $0.0001 per 1K tokens
        },
        "gpt-4o-mini": {
            "input": 0.00015 / 1000,  # $0.00015 per 1K input tokens
            "output": 0.0006 / 1000,  # $0.0006 per 1K output tokens
        },
        "gpt-4o": {
            "input": 0.005 / 1000,
            "output": 0.015 / 1000,
        },
    },
    "anthropic": {
        "claude-3-5-sonnet-20241022": {
            "input": 0.003 / 1000,  # $3 per 1M input tokens
            "output": 0.015 / 1000,  # $15 per 1M output tokens
        },
        "claude-3-opus": {
            "input": 0.015 / 1000,
            "output": 0.075 / 1000,
        },
        "claude-3-haiku": {
            "input": 0.00025 / 1000,
            "output": 0.00125 / 1000,
        },
    },
}


class CostTracker:
    """Service for tracking and logging AI operation costs."""

    def __init__(self, session: AsyncSession):
        """Initialize cost tracker.

        Args:
            session: SQLAlchemy async session for database operations
        """
        self.session = session

    def _calculate_cost(
        self,
        provider: str,
        model_name: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """Calculate cost for an AI operation.

        Args:
            provider: AI provider (openai, anthropic)
            model_name: Model identifier
            prompt_tokens: Input/prompt tokens
            completion_tokens: Output/completion tokens

        Returns:
            Estimated cost in USD
        """
        provider_pricing = PRICING.get(provider, {})
        model_pricing = provider_pricing.get(model_name, {})

        if not model_pricing:
            logger.warning(
                "No pricing data for model",
                provider=provider,
                model=model_name,
            )
            return 0.0

        input_cost = prompt_tokens * model_pricing.get("input", 0)
        output_cost = completion_tokens * model_pricing.get("output", 0)

        return input_cost + output_cost

    async def log_operation(
        self,
        operation_type: str,
        model_name: str,
        provider: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        duration_ms: int | None = None,
        request_payload: dict[str, Any] | None = None,
        response_metadata: dict[str, Any] | None = None,
        error_message: str | None = None,
    ) -> AIOperationLog:
        """Log an AI operation with cost tracking.

        Args:
            operation_type: Type of operation (embedding, summarization, etc.)
            model_name: AI model identifier
            provider: AI provider (openai, anthropic)
            prompt_tokens: Input tokens
            completion_tokens: Output tokens
            duration_ms: Operation duration in milliseconds
            request_payload: Sanitized request data
            response_metadata: Response metadata
            error_message: Error message if operation failed

        Returns:
            Created AIOperationLog instance
        """
        total_tokens = prompt_tokens + completion_tokens
        cost_usd = self._calculate_cost(
            provider=provider,
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )

        log_entry = AIOperationLog(
            operation_type=operation_type,
            model_name=model_name,
            provider=provider,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            duration_ms=duration_ms,
            request_payload=request_payload,
            response_metadata=response_metadata,
            error_message=error_message,
        )

        self.session.add(log_entry)

        # Don't commit here - let the caller control transaction
        # await self.session.commit()

        logger.info(
            "AI operation logged",
            operation=operation_type,
            model=model_name,
            tokens=total_tokens,
            cost=f"${cost_usd:.6f}",
            duration_ms=duration_ms,
            error=error_message is not None,
        )

        return log_entry

    async def get_cost_summary(
        self,
        start_date: Any | None = None,
        end_date: Any | None = None,
    ) -> dict[str, Any]:
        """Get cost summary for a date range.

        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)

        Returns:
            Dictionary with cost breakdown by operation type and model
        """
        from sqlalchemy import func, select

        # Build query
        query = select(
            AIOperationLog.operation_type,
            AIOperationLog.model_name,
            func.count(AIOperationLog.id).label("count"),
            func.sum(AIOperationLog.total_tokens).label("total_tokens"),
            func.sum(AIOperationLog.cost_usd).label("total_cost"),
        ).group_by(
            AIOperationLog.operation_type,
            AIOperationLog.model_name,
        )

        if start_date:
            query = query.where(AIOperationLog.created_at >= start_date)
        if end_date:
            query = query.where(AIOperationLog.created_at <= end_date)

        result = await self.session.execute(query)
        rows = result.all()

        summary = {
            "operations": [
                {
                    "operation_type": row.operation_type,
                    "model_name": row.model_name,
                    "count": row.count,
                    "total_tokens": row.total_tokens or 0,
                    "total_cost_usd": float(row.total_cost or 0),
                }
                for row in rows
            ],
            "total_cost_usd": sum(float(row.total_cost or 0) for row in rows),
            "total_operations": sum(row.count for row in rows),
        }

        return summary
