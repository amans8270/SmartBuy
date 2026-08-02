"""Unit tests for MultiProviderLLMClient with Vercel AI Gateway 3rd fallback and sticky failover behavior."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.shared.interfaces.llm_client import (
    GeminiGroqLLMClient,
    GeminiHandler,
    GroqHandler,
    MultiProviderLLMClient,
    ProviderHandler,
    VercelAIGatewayHandler,
)


class DummySuccessHandler(ProviderHandler):
    def __init__(self, name: str, model: str, response_text: str) -> None:
        super().__init__(name=name, model=model)
        self.response_text = response_text
        self.call_count = 0

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        self.call_count += 1
        return self.response_text


class DummyFailingHandler(ProviderHandler):
    def __init__(self, name: str, model: str, error_message: str = "Provider error") -> None:
        super().__init__(name=name, model=model)
        self.error_message = error_message
        self.call_count = 0

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        self.call_count += 1
        raise RuntimeError(self.error_message)


@pytest.mark.asyncio
async def test_multi_provider_client_primary_success():
    """Test that primary provider is used when it succeeds."""
    p1 = DummySuccessHandler("gemini", "gemini-2.0-flash", "Gemini response")
    p2 = DummySuccessHandler("groq", "llama-3.3-70b-versatile", "Groq response")
    p3 = DummySuccessHandler("vercel", "poolside/laguna-s-2.1-free", "Vercel response")

    client = MultiProviderLLMClient(
        gemini_api_key=None,
        groq_api_key=None,
        vercel_api_key=None,
    )
    client._providers = [p1, p2, p3]

    res1 = await client.complete("sys", "user")
    assert res1 == "Gemini response"
    assert client.active_provider_name == "gemini"
    assert p1.call_count == 1
    assert p2.call_count == 0
    assert p3.call_count == 0


@pytest.mark.asyncio
async def test_multi_provider_client_sticky_failover_sequence():
    """Test sticky failover: Gemini fails -> switch to Groq & keep using Groq. Then Groq fails -> switch to Vercel & keep using Vercel."""
    p1 = DummyFailingHandler("gemini", "gemini-2.0-flash", "Gemini 429 Rate Limit")
    p2 = DummySuccessHandler("groq", "llama-3.3-70b-versatile", "Groq response")
    p3 = DummySuccessHandler("vercel", "poolside/laguna-s-2.1-free", "Vercel response")

    client = MultiProviderLLMClient(
        gemini_api_key=None,
        groq_api_key=None,
        vercel_api_key=None,
    )
    client._providers = [p1, p2, p3]

    # Call 1: Gemini fails, switches to Groq, Groq succeeds
    res1 = await client.complete("sys", "user")
    assert res1 == "Groq response"
    assert client.active_provider_name == "groq"
    assert p1.call_count == 1
    assert p2.call_count == 1
    assert p3.call_count == 0

    # Call 2: Starts with Groq! (Sticky behavior verified)
    res2 = await client.complete("sys", "user 2")
    assert res2 == "Groq response"
    assert client.active_provider_name == "groq"
    assert p1.call_count == 1  # Gemini was not retried!
    assert p2.call_count == 2
    assert p3.call_count == 0

    # Now make Groq fail
    p2_failing = DummyFailingHandler("groq", "llama-3.3-70b-versatile", "Groq 500 Server Error")
    client._providers[1] = p2_failing

    # Call 3: Groq fails, switches to Vercel AI Gateway (poolside/laguna-s-2.1-free)
    res3 = await client.complete("sys", "user 3")
    assert res3 == "Vercel response"
    assert client.active_provider_name == "vercel"
    assert p2_failing.call_count == 1
    assert p3.call_count == 1

    # Call 4: Starts with Vercel! (Sticky behavior verified)
    res4 = await client.complete("sys", "user 4")
    assert res4 == "Vercel response"
    assert client.active_provider_name == "vercel"
    assert p3.call_count == 2


@pytest.mark.asyncio
async def test_multi_provider_client_all_fail():
    """Test behavior when all providers fail."""
    p1 = DummyFailingHandler("gemini", "g-1", "Error 1")
    p2 = DummyFailingHandler("groq", "g-2", "Error 2")
    p3 = DummyFailingHandler("vercel", "v-1", "Error 3")

    client = MultiProviderLLMClient(
        gemini_api_key=None,
        groq_api_key=None,
        vercel_api_key=None,
    )
    client._providers = [p1, p2, p3]

    with pytest.raises(RuntimeError) as exc_info:
        await client.complete("sys", "user")

    assert "All configured LLM providers failed" in str(exc_info.value)
    assert p1.call_count == 1
    assert p2.call_count == 1
    assert p3.call_count == 1


@pytest.mark.asyncio
async def test_vercel_ai_gateway_handler_http_call():
    """Test VercelAIGatewayHandler OpenAI-compatible HTTP payload structure."""
    handler = VercelAIGatewayHandler(
        api_key="vck_test_key",
        model="poolside/laguna-s-2.1-free",
        base_url="https://ai-gateway.vercel.sh/v1",
        temperature=0.3,
        max_tokens=1024,
    )

    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json = MagicMock(
        return_value={
            "choices": [
                {
                    "message": {
                        "content": "Laguna model analysis result"
                    }
                }
            ]
        }
    )

    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=mock_response)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("httpx.AsyncClient", return_value=mock_client):
        result = await handler.invoke("System prompt", "User prompt")
        assert result == "Laguna model analysis result"

        mock_client.post.assert_called_once()
        call_args, call_kwargs = mock_client.post.call_args
        assert call_args[0] == "https://ai-gateway.vercel.sh/v1/chat/completions"
        assert call_kwargs["headers"]["Authorization"] == "Bearer vck_test_key"
        assert call_kwargs["json"]["model"] == "poolside/laguna-s-2.1-free"
        assert call_kwargs["json"]["messages"][0]["content"] == "System prompt"
        assert call_kwargs["json"]["messages"][1]["content"] == "User prompt"


@pytest.mark.asyncio
async def test_gemini_groq_legacy_alias():
    """Test GeminiGroqLLMClient legacy alias instantiation."""
    client = GeminiGroqLLMClient(
        gemini_api_key="gkey",
        groq_api_key="groqkey",
        vercel_api_key="vckey",
    )
    assert len(client._providers) == 3
    assert client.active_provider_name == "gemini"


@pytest.mark.asyncio
async def test_scoped_llm_client_load_balancing():
    """Test that scoped clients start at different provider indices to balance load."""
    p1 = DummySuccessHandler("gemini", "gemini-2.0-flash", "Gemini response")
    p2 = DummySuccessHandler("groq", "llama-3.3-70b-versatile", "Groq response")
    p3 = DummySuccessHandler("vercel", "poolside/laguna-s-2.1-free", "Vercel response")

    master_client = MultiProviderLLMClient()
    master_client._providers = [p1, p2, p3]

    agent1_client = master_client.get_scoped_client("Trend AI", offset=0)
    agent2_client = master_client.get_scoped_client("Momentum AI", offset=1)
    agent3_client = master_client.get_scoped_client("Price Action AI", offset=2)

    res1 = await agent1_client.complete("sys", "user 1")
    res2 = await agent2_client.complete("sys", "user 2")
    res3 = await agent3_client.complete("sys", "user 3")

    assert res1 == "Gemini response"
    assert res2 == "Groq response"
    assert res3 == "Vercel response"

    assert p1.call_count == 1
    assert p2.call_count == 1
    assert p3.call_count == 1


@pytest.mark.asyncio
async def test_scoped_llm_client_failover_callback():
    """Test that when a scoped client provider fails, the failover callback is invoked."""
    failover_records = []

    def on_failover_cb(**kwargs):
        failover_records.append(kwargs)

    p1 = DummyFailingHandler("gemini", "gemini-2.0-flash", "429 Rate Limit")
    p2 = DummySuccessHandler("groq", "llama-3.3-70b-versatile", "Groq response")

    master_client = MultiProviderLLMClient(
        gemini_api_key=None,
        groq_api_key=None,
        vercel_api_key=None,
        on_failover=on_failover_cb,
    )
    master_client._providers = [p1, p2]

    scoped = master_client.get_scoped_client("Volume AI", offset=0)
    res = await scoped.complete("sys", "user")

    assert res == "Groq response"
    assert len(failover_records) == 1
    assert failover_records[0]["scope_name"] == "Volume AI"
    assert failover_records[0]["failed_provider"] == "gemini"
    assert failover_records[0]["new_provider"] == "groq"

