"""Unified LLM client using OpenRouter as gateway."""

import time
from typing import Any, Literal

import httpx

from ..config.logging import get_logger
from ..config.settings import settings

logger = get_logger(__name__)


# Model mapping: short names to OpenRouter model IDs
MODEL_MAPPING = {
    # Embeddings
    "text-embedding-ada-002": "openai/text-embedding-ada-002",
    "text-embedding-3-small": "openai/text-embedding-3-small",
    "text-embedding-3-large": "openai/text-embedding-3-large",
    # Fast/Cheap (summarization, scoring)
    "gpt-4o-mini": "openai/gpt-4o-mini",
    "gpt-4o-mini-2024-07-18": "openai/gpt-4o-mini-2024-07-18",
    "claude-3-haiku": "anthropic/claude-3-haiku",
    # High-quality drafting
    "claude-3-5-sonnet": "anthropic/claude-3.5-sonnet",
    "claude-3-5-sonnet-20241022": "anthropic/claude-3.5-sonnet-20241022",
    "claude-3-opus": "anthropic/claude-3-opus",
    # Alternatives
    "gpt-4o": "openai/gpt-4o",
    "gpt-4o-2024-11-20": "openai/gpt-4o-2024-11-20",
    "gpt-4-turbo": "openai/gpt-4-turbo",
    "gemini-pro": "google/gemini-pro",
    "gemini-1.5-pro": "google/gemini-pro-1.5",
    "gemini-1.5-flash": "google/gemini-flash-1.5",
    "mistral-large": "mistralai/mistral-large-latest",
    "mistral-small": "mistralai/mistral-small",
    "llama-3.1-70b": "meta-llama/llama-3.1-70b-instruct",
    "llama-3.1-8b": "meta-llama/llama-3.1-8b-instruct",
    "deepseek-chat": "deepseek/deepseek-chat",
    "qwen-2.5-72b": "qwen/qwen-2.5-72b-instruct",
}

# Fallback chains for different task types
FALLBACK_CHAINS = {
    "drafting": [
        "anthropic/claude-3.5-sonnet",
        "openai/gpt-4o",
        "google/gemini-pro-1.5",
    ],
    "summarization": [
        "openai/gpt-4o-mini",
        "anthropic/claude-3-haiku",
        "mistralai/mistral-small",
    ],
    "scoring": [
        "openai/gpt-4o-mini",
        "anthropic/claude-3-haiku",
    ],
    "embedding": [
        "openai/text-embedding-ada-002",
    ],
}


class OpenRouterClient:
    """Unified LLM client using OpenRouter gateway."""

    BASE_URL = "https://openrouter.ai/api/v1"

    def __init__(
        self,
        api_key: str | None = None,
        app_name: str = "AI Content Workflow",
        site_url: str | None = None,
        timeout: int = 60,
    ):
        """Initialize OpenRouter client.

        Args:
            api_key: OpenRouter API key (defaults to settings)
            app_name: Application name for OpenRouter logging
            site_url: Site URL for OpenRouter ranking (optional)
            timeout: Request timeout in seconds
        """
        self.api_key = api_key or getattr(settings, "openrouter_api_key", None)
        if not self.api_key:
            raise ValueError("OpenRouter API key is required")

        self.app_name = app_name
        self.site_url = site_url
        self.timeout = timeout

        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            timeout=timeout,
            headers=self._build_headers(),
        )

    def _build_headers(self) -> dict[str, str]:
        """Build request headers."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "X-Title": self.app_name,
        }
        if self.site_url:
            headers["HTTP-Referer"] = self.site_url
        return headers

    def _resolve_model(self, model: str) -> str:
        """Resolve model short name to OpenRouter model ID.

        Args:
            model: Model name (short or full)

        Returns:
            Full OpenRouter model ID
        """
        # If already a full OpenRouter ID (contains /), use as-is
        if "/" in model:
            return model
        # Otherwise, look up in mapping
        return MODEL_MAPPING.get(model, model)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str = "gpt-4o-mini",
        max_tokens: int = 1000,
        temperature: float = 0.7,
        task_type: Literal["drafting", "summarization", "scoring"] | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Create a chat completion.

        Args:
            messages: List of message dicts with role and content
            model: Model name (short or full OpenRouter ID)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            task_type: Task type for fallback chain (optional)
            **kwargs: Additional parameters to pass to API

        Returns:
            OpenAI-compatible response dict

        Raises:
            httpx.HTTPError: If all attempts fail
        """
        resolved_model = self._resolve_model(model)
        models_to_try = [resolved_model]

        # Add fallback models if task_type specified
        if task_type and task_type in FALLBACK_CHAINS:
            fallbacks = [m for m in FALLBACK_CHAINS[task_type] if m != resolved_model]
            models_to_try.extend(fallbacks)

        last_error = None
        for attempt_model in models_to_try:
            start_time = time.time()
            try:
                logger.info(
                    "Calling OpenRouter chat completion",
                    model=attempt_model,
                    max_tokens=max_tokens,
                )

                response = await self._client.post(
                    "/chat/completions",
                    json={
                        "model": attempt_model,
                        "messages": messages,
                        "max_tokens": max_tokens,
                        "temperature": temperature,
                        **kwargs,
                    },
                )
                response.raise_for_status()
                result = response.json()

                duration_ms = int((time.time() - start_time) * 1000)
                logger.info(
                    "OpenRouter chat completion successful",
                    model=attempt_model,
                    duration_ms=duration_ms,
                    tokens=result.get("usage", {}).get("total_tokens"),
                )

                return result

            except httpx.HTTPStatusError as e:
                duration_ms = int((time.time() - start_time) * 1000)
                last_error = e
                logger.warning(
                    "OpenRouter chat completion failed, trying fallback",
                    model=attempt_model,
                    status_code=e.response.status_code,
                    duration_ms=duration_ms,
                    error=str(e),
                )
                continue

            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                last_error = e
                logger.error(
                    "OpenRouter chat completion error",
                    model=attempt_model,
                    duration_ms=duration_ms,
                    error=str(e),
                )
                continue

        # All models failed
        raise last_error or Exception("All models failed")

    async def create_embedding(
        self,
        text: str | list[str],
        model: str = "text-embedding-ada-002",
    ) -> dict[str, Any]:
        """Create embeddings for text.

        Args:
            text: Text or list of texts to embed
            model: Embedding model name

        Returns:
            OpenAI-compatible embedding response

        Raises:
            httpx.HTTPError: If request fails
        """
        resolved_model = self._resolve_model(model)
        start_time = time.time()

        try:
            logger.info(
                "Calling OpenRouter embeddings",
                model=resolved_model,
                input_count=1 if isinstance(text, str) else len(text),
            )

            response = await self._client.post(
                "/embeddings",
                json={
                    "model": resolved_model,
                    "input": text,
                },
            )
            response.raise_for_status()
            result = response.json()

            duration_ms = int((time.time() - start_time) * 1000)
            logger.info(
                "OpenRouter embeddings successful",
                model=resolved_model,
                duration_ms=duration_ms,
            )

            return result

        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            logger.error(
                "OpenRouter embeddings failed",
                model=resolved_model,
                duration_ms=duration_ms,
                error=str(e),
            )
            raise

    async def list_models(self) -> list[dict[str, Any]]:
        """List available models and their pricing.

        Returns:
            List of model info dicts with pricing
        """
        try:
            response = await self._client.get("/models")
            response.raise_for_status()
            return response.json().get("data", [])
        except Exception as e:
            logger.error("Failed to list OpenRouter models", error=str(e))
            raise

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()
        logger.info("OpenRouter client closed")


# Convenience function for quick usage
async def get_openrouter_client() -> OpenRouterClient:
    """Get a configured OpenRouter client instance."""
    return OpenRouterClient()
