from abc import ABC, abstractmethod
from typing import Any, Literal

from pydantic import BaseModel, Field


class AIMessage(BaseModel):
    """Normalized chat message structure."""
    role: Literal["system", "user", "assistant", "function"] = "user"
    content: str = Field(..., min_length=1)


class AICompletionRequest(BaseModel):
    """Provider-agnostic request model for AI text generation / completions."""
    messages: list[AIMessage] = Field(..., min_length=1)
    prompt: str | None = Field(None, description="Optional primary prompt text")
    model: str | None = Field(None, description="Optional override for model ID")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=1024, gt=0)
    stream: bool = Field(default=False)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        if not self.prompt and self.messages:
            self.prompt = self.messages[-1].content


class AITokenUsage(BaseModel):
    """Token consumption telemetry."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class AICompletionResponse(BaseModel):
    """Standardized response format returned across all AI provider adapters."""
    content: str
    model: str
    provider: str
    finish_reason: str | None = None
    usage: AITokenUsage = Field(default_factory=AITokenUsage)
    latency_ms: int = 0


class BaseAIAdapter(ABC):
    """Abstract interface defining required methods for any AI provider integration."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Name of the AI provider (e.g., 'openai', 'anthropic', 'gemini')."""
        pass

    @abstractmethod
    async def complete(self, request: AICompletionRequest) -> AICompletionResponse:
        """
        Send completion request to upstream provider and return standardized response.
        Must handle timeouts, rate-limits, auth errors, and response mapping.
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify upstream provider reachability and credential validity."""
        pass
