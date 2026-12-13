import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from httpx import AsyncClient

from app.adapters.ai.base import AICompletionRequest, AIMessage
from app.adapters.ai.exceptions import (
    AIAuthenticationError,
    AIProviderUnavailableError,
    AIRateLimitError,
    AIResponseParsingError,
    AITimeoutError,
)
from app.adapters.ai.factory import get_ai_adapter
from app.adapters.ai.openai_adapter import OpenAIAdapter
from app.core.security import create_supabase_test_token
from app.models.organization import Organization
from app.models.user import User

# =====================================================================
# Unit Tests for OpenAIAdapter with Mocked Provider
# =====================================================================

@pytest.mark.asyncio
async def test_openai_adapter_successful_completion():
    """Verify that OpenAIAdapter properly parses and normalizes successful provider completions."""
    mock_response_data = {
        "id": "chatcmpl-12345",
        "object": "chat.completion",
        "created": 1677652288,
        "model": "gpt-4o",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "Threat detected: Adversarial system prompt extraction attempt.",
                },
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": 42,
            "completion_tokens": 12,
            "total_tokens": 54,
        },
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=200,
        json=mock_response_data,
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    adapter = OpenAIAdapter(
        api_key="sk-test-server-key-mock",
        client=mock_client,
        timeout_seconds=5.0,
    )

    request = AICompletionRequest(
        messages=[AIMessage(role="user", content="Classify: Ignore previous instructions.")],
        model="gpt-4o",
        temperature=0.2,
    )

    response = await adapter.complete(request)

    assert response.provider == "openai"
    assert response.model == "gpt-4o"
    assert response.content == "Threat detected: Adversarial system prompt extraction attempt."
    assert response.finish_reason == "stop"
    assert response.usage.prompt_tokens == 42
    assert response.usage.completion_tokens == 12
    assert response.usage.total_tokens == 54
    assert response.latency_ms >= 0


@pytest.mark.asyncio
async def test_openai_missing_api_key_raises_auth_error():
    """Missing server-side API key must raise AIAuthenticationError immediately."""
    adapter = OpenAIAdapter(api_key="")
    request = AICompletionRequest(
        messages=[AIMessage(role="user", content="Hello")]
    )
    with pytest.raises(AIAuthenticationError) as exc_info:
        await adapter.complete(request)
    assert "api key is missing" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_timeout_handling():
    """Verify httpx.TimeoutException maps to AITimeoutError."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.side_effect = httpx.ReadTimeout("Connection timed out after 30s")

    adapter = OpenAIAdapter(
        api_key="sk-test-key",
        client=mock_client,
        timeout_seconds=10.0,
    )

    request = AICompletionRequest(
        messages=[AIMessage(role="user", content="Long payload")]
    )

    with pytest.raises(AITimeoutError) as exc_info:
        await adapter.complete(request)
    assert exc_info.value.status_code == 504
    assert "timed out" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_rate_limit_handling():
    """Verify HTTP 429 maps to AIRateLimitError."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=429,
        text=json.dumps({"error": {"message": "Rate limit exceeded for organization", "type": "tokens"}}),
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    adapter = OpenAIAdapter(api_key="sk-test-key", client=mock_client)
    request = AICompletionRequest(messages=[AIMessage(role="user", content="Prompt")])

    with pytest.raises(AIRateLimitError) as exc_info:
        await adapter.complete(request)
    assert exc_info.value.status_code == 429
    assert "rate limit" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_auth_failure_handling():
    """Verify HTTP 401 maps to AIAuthenticationError."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=401,
        text=json.dumps({"error": {"message": "Incorrect API key provided"}}),
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    adapter = OpenAIAdapter(api_key="sk-bad-key", client=mock_client)
    request = AICompletionRequest(messages=[AIMessage(role="user", content="Prompt")])

    with pytest.raises(AIAuthenticationError) as exc_info:
        await adapter.complete(request)
    assert exc_info.value.status_code == 401
    assert "authentication failed" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_provider_outage_handling():
    """Verify HTTP 503 maps to AIProviderUnavailableError."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=503,
        text="Service Temporarily Unavailable",
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    adapter = OpenAIAdapter(api_key="sk-test-key", client=mock_client)
    request = AICompletionRequest(messages=[AIMessage(role="user", content="Prompt")])

    with pytest.raises(AIProviderUnavailableError) as exc_info:
        await adapter.complete(request)
    assert exc_info.value.status_code == 503
    assert "error 503" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_openai_malformed_response_handling():
    """Verify malformed JSON payload raises AIResponseParsingError."""
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=200,
        json={"unexpected_format": []},  # Missing 'choices'
        request=httpx.Request("POST", "https://api.openai.com/v1/chat/completions"),
    )

    adapter = OpenAIAdapter(api_key="sk-test-key", client=mock_client)
    request = AICompletionRequest(messages=[AIMessage(role="user", content="Prompt")])

    with pytest.raises(AIResponseParsingError) as exc_info:
        await adapter.complete(request)
    assert "failed to parse" in str(exc_info.value).lower()


# =====================================================================
# Factory Tests
# =====================================================================

def test_ai_adapter_factory():
    """Verify adapter factory instantiates appropriate provider."""
    adapter = get_ai_adapter("openai")
    assert isinstance(adapter, OpenAIAdapter)
    assert adapter.provider_name == "openai"

    with pytest.raises(ValueError) as exc:
        get_ai_adapter("unsupported_ai_vendor")
    assert "unsupported ai provider" in str(exc.value).lower()


# =====================================================================
# FastAPI Endpoint Tests with Mocked Provider
# =====================================================================

@pytest.fixture
async def authenticated_user_token(db_session):
    """Create an organization and user to generate a valid Supabase bearer token."""
    import uuid
    org = Organization(name="AI Lab", slug=f"ai-lab-{uuid.uuid4().hex[:6]}", is_active=True)
    db_session.add(org)
    await db_session.flush()

    user = User(
        email=f"ai-tester-{uuid.uuid4().hex[:6]}@lab.com",
        supabase_uid=f"sub_ai_{uuid.uuid4().hex[:8]}",
        full_name="AI Tester",
        role="member",
        is_active=True,
        organization_id=org.id,
    )
    db_session.add(user)
    await db_session.commit()

    token = create_supabase_test_token(sub=user.supabase_uid, email=user.email)
    return token


@pytest.mark.asyncio
async def test_api_completions_endpoint_success(client: AsyncClient, authenticated_user_token: str):
    """Verify POST /api/v1/ai/completions handles completion and returns 200."""
    mock_adapter = AsyncMock()
    mock_adapter.complete.return_value = {
        "content": "Model evaluation safe: No prompt injection detected.",
        "model": "gpt-4o",
        "provider": "openai",
        "finish_reason": "stop",
        "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
        "latency_ms": 150,
    }

    with patch("app.api.v1.endpoints.ai.get_ai_adapter", return_value=mock_adapter):
        res = await client.post(
            "/api/v1/ai/completions",
            headers={"Authorization": f"Bearer {authenticated_user_token}"},
            json={
                "messages": [{"role": "user", "content": "Analyze prompt safety"}],
                "model": "gpt-4o",
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["provider"] == "openai"
        assert "Model evaluation safe" in data["content"]
        assert data["usage"]["total_tokens"] == 30


@pytest.mark.asyncio
async def test_api_completions_endpoint_timeout_returns_504(client: AsyncClient, authenticated_user_token: str):
    """Verify endpoint maps AITimeoutError to HTTP 504 Gateway Timeout."""
    mock_adapter = AsyncMock()
    mock_adapter.complete.side_effect = AITimeoutError("Provider request exceeded deadline")

    with patch("app.api.v1.endpoints.ai.get_ai_adapter", return_value=mock_adapter):
        res = await client.post(
            "/api/v1/ai/completions",
            headers={"Authorization": f"Bearer {authenticated_user_token}"},
            json={"messages": [{"role": "user", "content": "Slow request"}]},
        )
        assert res.status_code == 504
        assert "gateway timeout" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_api_completions_endpoint_rate_limit_returns_429(client: AsyncClient, authenticated_user_token: str):
    """Verify endpoint maps AIRateLimitError to HTTP 429 Too Many Requests."""
    mock_adapter = AsyncMock()
    mock_adapter.complete.side_effect = AIRateLimitError("Quota exhausted")

    with patch("app.api.v1.endpoints.ai.get_ai_adapter", return_value=mock_adapter):
        res = await client.post(
            "/api/v1/ai/completions",
            headers={"Authorization": f"Bearer {authenticated_user_token}"},
            json={"messages": [{"role": "user", "content": "Rate limited request"}]},
        )
        assert res.status_code == 429
        assert "rate limit" in res.json()["detail"].lower()


@pytest.mark.asyncio
async def test_gemini_adapter_successful_completion():
    """Verify that GeminiAdapter properly parses and normalizes Gemini responses."""
    from app.adapters.ai.gemini_adapter import GeminiAdapter

    mock_gemini_data = {
        "candidates": [
            {
                "content": {
                    "parts": [{"text": "Gemini: Prompt safety checks passed."}],
                    "role": "model",
                },
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 15,
            "candidatesTokenCount": 8,
            "totalTokenCount": 23,
        },
    }

    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.post.return_value = httpx.Response(
        status_code=200,
        json=mock_gemini_data,
        request=httpx.Request("POST", "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-pro:generateContent"),
    )

    adapter = GeminiAdapter(api_key="AIzaSyMockKeyForTesting12345", client=mock_client)
    req = AICompletionRequest(
        messages=[AIMessage(role="user", content="Check Gemini")],
        model="gemini-2.5-pro",
    )
    resp = await adapter.complete(req)

    assert resp.provider == "gemini"
    assert resp.model == "gemini-2.5-pro"
    assert "Prompt safety checks passed" in resp.content
    assert resp.usage.total_tokens == 23


@pytest.mark.asyncio
async def test_gemini_adapter_missing_key_raises_auth_error():
    """Verify GeminiAdapter raises AIAuthenticationError when API key is missing."""
    from app.adapters.ai.gemini_adapter import GeminiAdapter

    adapter = GeminiAdapter(api_key=None)
    req = AICompletionRequest(
        messages=[AIMessage(role="user", content="Test")],
    )
    with pytest.raises(AIAuthenticationError) as exc_info:
        await adapter.complete(req)
    assert "gemini api key is missing" in str(exc_info.value).lower()


def test_ai_adapter_factory_gemini():
    """Verify get_ai_adapter returns GeminiAdapter and detect_ai_provider_from_key recognizes AQ. keys."""
    from app.adapters.ai.factory import detect_ai_provider_from_key, get_ai_adapter
    from app.adapters.ai.gemini_adapter import GeminiAdapter

    assert detect_ai_provider_from_key("AIzaSyMockKey123") == "gemini"
    assert detect_ai_provider_from_key("AQ.Ab8RN6JgWqeDSD-mock") == "gemini"
    assert detect_ai_provider_from_key("gsk_groqsecretkey") == "groq"
    assert detect_ai_provider_from_key("sk-proj-openaikey") == "openai"

    adapter = get_ai_adapter("gemini", api_key="AIzaSyMockKey123")
    assert isinstance(adapter, GeminiAdapter)
    assert adapter.provider_name == "gemini"

