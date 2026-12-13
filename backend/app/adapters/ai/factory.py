
from app.adapters.ai.base import BaseAIAdapter
from app.adapters.ai.gemini_adapter import GeminiAdapter
from app.adapters.ai.groq_adapter import GroqAdapter
from app.adapters.ai.openai_adapter import OpenAIAdapter
from app.core.config import settings


def detect_ai_provider_from_key(api_key: str | None) -> str | None:
    """
    Intelligently auto-detect the AI provider from the API key format/prefix.
    - Groq: starts with 'gsk_'
    - Google Gemini: starts with 'AIza'
    - OpenAI: starts with 'sk-proj-', 'sk-', 'sess-', or 'org-'
    """
    if not api_key or not isinstance(api_key, str):
        return None
    key = api_key.strip()
    if key.startswith("gsk_"):
        return "groq"
    if key.startswith("AIza") or key.startswith("AQ.") or key.startswith("AQ"):
        return "gemini"
    if key.startswith("sk-") or key.startswith("sess-") or key.startswith("org-"):
        return "openai"
    return None


def get_ai_adapter(
    provider_name: str | None = None,
    api_key: str | None = None,
) -> BaseAIAdapter:
    """
    Factory function to retrieve the configured AI provider adapter.
    Defaults to settings.DEFAULT_AI_PROVIDER ('openai').
    """
    provider = (provider_name or settings.DEFAULT_AI_PROVIDER).lower()

    if provider == "openai":
        return OpenAIAdapter(api_key=api_key)
    elif provider in ("gemini", "google"):
        return GeminiAdapter(api_key=api_key)
    elif provider in ("groq", "groqcloud"):
        return GroqAdapter(api_key=api_key)
    else:
        raise ValueError(
            f"Unsupported AI provider: '{provider}'. Supported providers: ['openai', 'gemini', 'groq']"
        )

