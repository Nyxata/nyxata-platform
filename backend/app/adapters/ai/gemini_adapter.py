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


class GeminiAdapter(BaseAIAdapter):
    """
    Google Gemini implementation of BaseAIAdapter.
    Securely communicates with Google Generative Language API, enforces timeouts,
    and normalizes responses to standard AICompletionResponse.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str | None = None,
        timeout_seconds: float | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else getattr(settings, "GEMINI_API_KEY", None)
        )
        self.base_url = (
            base_url or getattr(settings, "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta")
        ).rstrip("/")
        self.default_model = (
            default_model or getattr(settings, "GEMINI_DEFAULT_MODEL", "gemini-2.5-flash")
        )
        self.timeout_seconds = timeout_seconds or settings.AI_REQUEST_TIMEOUT_SECONDS
        self._external_client = client

    @property
    def provider_name(self) -> str:
        return "gemini"

    def _validate_key(self) -> str:
        if not self.api_key or not self.api_key.strip():
            raise AIAuthenticationError(
                "Gemini API key is missing. Ensure GEMINI_API_KEY is configured in server environment or admin master key is provided.",
                provider=self.provider_name,
                status_code=401,
            )
        return self.api_key.strip()

    async def complete(self, request: AICompletionRequest) -> AICompletionResponse:
        """
        Execute chat completion through Google Gemini API.
        """
        api_key = self._validate_key()
        model = request.model or self.default_model
        # Strip any prefix like 'models/' if provided
        clean_model = model.replace("models/", "")
        if clean_model in ("gemini-1.5-flash", "gemini-flash"):
            clean_model = "gemini-2.5-flash"
        elif clean_model in ("gemini-1.5-pro", "gemini-pro"):
            clean_model = "gemini-2.5-pro"

        # Format messages for Gemini API
        # Gemini requires:
        # 1. The first message must have role 'user' (cannot start with 'model')
        # 2. Roles must strictly alternate: 'user' -> 'model' -> 'user' -> 'model'
        # 3. Parts must not be empty
        clean_messages = []
        for msg in request.messages:
            text = (msg.content or "").strip()
            if not text:
                continue
            role = "model" if msg.role == "assistant" else "user"
            clean_messages.append({"role": role, "content": text})

        # Remove leading 'model' messages if any
        while clean_messages and clean_messages[0]["role"] == "model":
            clean_messages.pop(0)

        # Merge consecutive turns with the same role
        merged_turns = []
        for msg in clean_messages:
            if merged_turns and merged_turns[-1]["role"] == msg["role"]:
                merged_turns[-1]["content"] += "\n\n" + msg["content"]
            else:
                merged_turns.append(dict(msg))

        # Ensure we have at least one user message
        if not merged_turns:
            prompt_text = (request.prompt or "Hello").strip() or "Hello"
            merged_turns.append({"role": "user", "content": prompt_text})

        contents = []
        for turn in merged_turns:
            contents.append({
                "role": turn["role"],
                "parts": [{"text": turn["content"]}],
            })

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_CIVIC_INTEGRITY", "threshold": "BLOCK_NONE"},
            ],
        }
        if request.max_tokens:
            payload["generationConfig"]["maxOutputTokens"] = request.max_tokens

        url = f"{self.base_url}/models/{clean_model}:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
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
                f"Gemini request timed out after {self.timeout_seconds}s: {str(exc)}",
                provider=self.provider_name,
                status_code=504,
            ) from exc
        except httpx.RequestError as exc:
            raise AIProviderUnavailableError(
                f"Failed to connect to Gemini service: {str(exc)}",
                provider=self.provider_name,
                status_code=502,
            ) from exc

        latency_ms = int((time.perf_counter() - start_time) * 1000)

        # Handle HTTP error statuses
        if response.status_code in (400, 401, 403):
            # Check for API key errors in 400 responses
            error_text = response.text
            if "API_KEY_INVALID" in error_text or response.status_code in (401, 403):
                raise AIAuthenticationError(
                    f"Gemini authentication failed: {error_text}",
                    provider=self.provider_name,
                    status_code=response.status_code,
                )
            raise AIAdapterError(
                f"Gemini client error {response.status_code}: {error_text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )
        elif response.status_code == 404:
            # If the requested model is not found, attempt fallback to gemini-2.5-flash
            if clean_model != "gemini-2.5-flash":
                fallback_url = f"{self.base_url}/models/gemini-2.5-flash:generateContent?key={api_key}"
                try:
                    if self._external_client:
                        fallback_res = await self._external_client.post(
                            fallback_url, json=payload, headers=headers, timeout=timeout
                        )
                    else:
                        async with httpx.AsyncClient(timeout=timeout) as client:
                            fallback_res = await client.post(fallback_url, json=payload, headers=headers)
                    if fallback_res.status_code == 200:
                        response = fallback_res
                        clean_model = "gemini-2.5-flash"
                except Exception:
                    pass
            if response.status_code != 200:
                raise AIAdapterError(
                    f"Gemini model '{clean_model}' not found on endpoint (404): {response.text}",
                    provider=self.provider_name,
                    status_code=404,
                )
        elif response.status_code == 429:
            raise AIRateLimitError(
                f"Gemini rate limit or quota exceeded: {response.text}",
                provider=self.provider_name,
                status_code=429,
            )
        elif response.status_code >= 500:
            raise AIProviderUnavailableError(
                f"Gemini server returned error {response.status_code}: {response.text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )
        elif response.status_code != 200:
            raise AIAdapterError(
                f"Gemini returned unexpected status {response.status_code}: {response.text}",
                provider=self.provider_name,
                status_code=response.status_code,
            )

        # Parse Gemini response
        try:
            data = response.json()
            if "error" in data:
                err_msg = data.get("error", {}).get("message", response.text)
                raise AIAdapterError(
                    f"Gemini API returned error: {err_msg}",
                    provider=self.provider_name,
                )

            candidates = data.get("candidates", [])
            content_text = ""
            finish_reason = None
            if candidates:
                candidate = candidates[0]
                finish_reason = candidate.get("finishReason")
                parts = candidate.get("content", {}).get("parts", [])
                content_text = "".join(p.get("text", "") for p in parts if p.get("text"))

            if not content_text:
                prompt_feedback = data.get("promptFeedback", {})
                block_reason = prompt_feedback.get("blockReason") or finish_reason
                if block_reason:
                    content_text = f"[Gemini Notice]: Upstream model returned no text (Reason: {block_reason})."
                else:
                    content_text = "[Gemini completed request without text output.]"

            usage_meta = data.get("usageMetadata", {})
            usage = AITokenUsage(
                prompt_tokens=usage_meta.get("promptTokenCount", 0),
                completion_tokens=usage_meta.get("candidatesTokenCount", 0),
                total_tokens=usage_meta.get("totalTokenCount", 0),
            )

            return AICompletionResponse(
                content=content_text,
                model=clean_model,
                provider=self.provider_name,
                finish_reason=finish_reason,
                usage=usage,
                latency_ms=latency_ms,
            )
        except (KeyError, IndexError, ValueError) as exc:
            raise AIResponseParsingError(
                f"Failed to parse Gemini response format: {str(exc)}",
                provider=self.provider_name,
            ) from exc

    async def health_check(self) -> bool:
        """Verify Gemini reachability and key configured."""
        if not self.api_key:
            return False
        try:
            url = f"{self.base_url}/models?key={self.api_key.strip()}"
            timeout = httpx.Timeout(5.0, connect=3.0)
            if self._external_client:
                res = await self._external_client.get(url, timeout=timeout)
            else:
                async with httpx.AsyncClient(timeout=timeout) as client:
                    res = await client.get(url)
            return res.status_code == 200
        except Exception:
            return False
