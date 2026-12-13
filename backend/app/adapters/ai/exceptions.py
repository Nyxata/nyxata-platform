class AIAdapterError(Exception):
    """Base exception for all AI provider adapter operations."""

    def __init__(self, message: str, provider: str = "unknown", status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.provider = provider
        self.status_code = status_code


class AIAuthenticationError(AIAdapterError):
    """Raised when provider API key or authentication is invalid."""
    pass


class AIRateLimitError(AIAdapterError):
    """Raised when upstream provider rate limits or quota are exceeded."""
    pass


class AITimeoutError(AIAdapterError):
    """Raised when upstream AI provider request times out."""
    pass


class AIProviderUnavailableError(AIAdapterError):
    """Raised when upstream AI provider returns 5xx or is unreachable."""
    pass


class AIResponseParsingError(AIAdapterError):
    """Raised when provider response format is unexpected or cannot be parsed."""
    pass
