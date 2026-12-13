import time

import httpx

from app.adapters.ai.base import (
    AICompletionRequest,
    AICompletionResponse,
    AITokenUsage,
    BaseAIAdapter,
)
from app.adapters.ai.exceptions import (
    AIAdapterError,
    AIAuthenticationError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponseParsingError,
    AITimeoutError,
)
from app.core.config import settings


class OpenAIAdapter(BaseAIAdapter):
    """
    OpenAI implementation of BaseAIAdapter.
    Securely manages API keys server-side, enforces timeouts, and normalizes responses.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str | None = None,
        timeout_seconds: float | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = settings.OPENAI_API_KEY if api_key is None else api_key
        self.base_url = (base_url or settings.OPENAI_BASE_URL).rstrip("/")
        self.default_model = default_model or settings.OPENAI_DEFAULT_MODEL
        self.timeout_seconds = timeout_seconds or settings.AI_REQUEST_TIMEOUT_SECONDS
        self._external_client = client

    @property
    def provider_name(self) -> str:
        return "openai"

    def _get_headers(self) -> dict[str, str]:
        if not self.api_key or not self.api_key.strip():
            raise AIAuthenticationError(
                "OpenAI API key is missing. Ensure OPENAI_API_KEY is configured in server environment.",
                provider=self.provider_name,
                status_code=401,
            )
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def complete(self, request: AICompletionRequest) -> AICompletionResponse:
        """
        Execute chat completion through OpenAI API with strict timeout and error handling.
        """
        model = request.model or self.default_model
        payload = {
            "model": model,
            "messages": [m.model_dump() for m in request.messages],
            "temperature": request.temperature,
            "stream": False,
        }
        if request.max_tokens:
            payload["max_tokens"] = request.max_tokens

        url = f"{self.base_url}/chat/completions"
        headers = self._get_headers()
        timeout = httpx.Timeout(self.timeout_seconds, connect=5.0)

        start_time = time.perf_counter()
        try:
            if self._external_client:
                response = await self._external_client.post(
                    url, json=payload, headers=headers, timeout=timeout
                )
            else:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    response = await client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AITimeoutError(
                f"OpenAI request timed out after {self.timeout_seconds}s: {str(exc)}",
                provider=self.provider_name,
                status_code=504,
            ) from exc
        except httpx.RequestError as exc:
            raise AIProviderUnavailableError(
                f"Failed to connect to OpenAI service: {str(exc)}",
                provider=self.provider_name,
                status_code=502,
            ) from exc

        latency_ms = int((time.perf_counter() - start_time) * 1000)

        # Handle HTTP error statuses
        if response.status_code == 401 or response.status_code == 403:
            raise AIAuthenticationError(
                f"OpenAI authentication failed: {response.text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )
        elif response.status_code == 429:
            raise AIRateLimitError(
                f"OpenAI rate limit or quota exceeded: {response.text}",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code >= 500:
            raise AIProviderUnavailableError(
                f"OpenAI server returned error {response.status_code}: {response.text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )
        elif response.status_code >= 400:
            raise AIAdapterError(
                f"OpenAI API client error {response.status_code}: {response.text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )

        # Parse JSON response
        try:
            data = response.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
            finish_reason = choice.get("finish_reason")

            usage_data = data.get("usage", {})
            usage = AITokenUsage(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            )

            return AICompletionResponse(
                content=content,
                model=data.get("model", model),
                provider=self.provider_name,
                finish_reason=finish_reason,
                usage=usage,
                latency_ms=latency_ms,
            )
        except (KeyError, IndexError, ValueError) as exc:
            raise AIResponseParsingError(
                f"Failed to parse OpenAI completion response format: {str(exc)}",
                provider=self.provider_name,
            ) from exc

    async def health_check(self) -> bool:
        """Verify OpenAI endpoint reachable and key configured."""
        if not self.api_key:
            return False
        try:
            headers = self._get_headers()
            timeout = httpx.Timeout(5.0, connect=3.0)
            url = f"{self.base_url}/models"
            if self._external_client:
                res = await self._external_client.get(url, headers=headers, timeout=timeout)
            else:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    res = await client.get(url, headers=headers)
            return res.status_code == 200
        except Exception:
            return False
