import httpx

from app.adapters.ai.exceptions import AIAuthenticationError
from app.adapters.ai.openai_adapter import OpenAIAdapter
from app.core.config import settings


class GroqAdapter(OpenAIAdapter):
    """
    Groq Cloud adapter using Groq's high-performance OpenAI-compatible Chat Completions API.
    Supports Llama 3.3, Llama 3.1, Mixtral, and Gemma models with sub-second latencies.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        default_model: str | None = None,
        timeout_seconds: float | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        groq_key = api_key if api_key is not None else getattr(settings, "GROQ_API_KEY", None)
        groq_url = (base_url or getattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1")).rstrip("/")
        groq_model = default_model or getattr(settings, "GROQ_DEFAULT_MODEL", "llama-3.3-70b-versatile")

        super().__init__(
            api_key=groq_key,
            base_url=groq_url,
            default_model=groq_model,
            timeout_seconds=timeout_seconds,
            client=client,
        )

    @property
    def provider_name(self) -> str:
        return "groq"

    def _get_headers(self) -> dict[str, str]:
        if not self.api_key or not self.api_key.strip():
            raise AIAuthenticationError(
                "Groq API key is missing. Ensure a valid Groq API key (gsk_...) is provided.",
                provider=self.provider_name,
                status_code=401,
            )
        return {
            "Authorization": f"Bearer {self.api_key.strip()}",
            "Content-Type": "application/json",
        }
