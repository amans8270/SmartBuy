"""LLM client abstraction with multi-provider fallback (Gemini primary, Groq 1st fallback, Vercel AI Gateway 2nd fallback) and sticky failover switching."""

from __future__ import annotations

import abc
from typing import Any

import httpx
import structlog
from langchain_core.messages import HumanMessage, SystemMessage

logger = structlog.get_logger(__name__)


class LLMClient(abc.ABC):
    """Abstract LLM client interface.

    All LLM interactions in SmartBuy go through this interface,
    allowing swappable backends (Gemini, Groq, Vercel AI Gateway, Mock).
    """

    @abc.abstractmethod
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Send a prompt to the LLM and return the response text.

        Args:
            system_prompt: System-level instructions for the LLM.
            user_prompt: The user message / query.

        Returns:
            The LLM's text response.
        """


class ProviderHandler:
    """Interface wrapper for an individual LLM provider."""

    def __init__(self, name: str, model: str) -> None:
        self.name = name
        self.model = model

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


class GeminiHandler(ProviderHandler):
    """Handler for Google Gemini models via langchain-google-genai."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> None:
        super().__init__(name="gemini", model=model)
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._llm: Any | None = None

    def _get_llm(self) -> Any:
        if self._llm is None:
            from langchain_google_genai import ChatGoogleGenerativeAI

            self._llm = ChatGoogleGenerativeAI(
                model=self.model,
                google_api_key=self.api_key,
                temperature=self.temperature,
                max_output_tokens=self.max_tokens,
            )
        return self._llm

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        llm = self._get_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = await llm.ainvoke(messages)
        return str(response.content).strip()


class GroqHandler(ProviderHandler):
    """Handler for Groq models via langchain-groq."""

    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.3-70b-versatile",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> None:
        super().__init__(name="groq", model=model)
        self.api_key = api_key
        self.temperature = temperature
        self.max_tokens = max_tokens
        self._llm: Any | None = None

    def _get_llm(self) -> Any:
        if self._llm is None:
            from langchain_groq import ChatGroq

            self._llm = ChatGroq(
                model=self.model,
                groq_api_key=self.api_key,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
        return self._llm

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        llm = self._get_llm()
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        response = await llm.ainvoke(messages)
        return str(response.content).strip()


class VercelAIGatewayHandler(ProviderHandler):
    """Handler for Vercel AI Gateway free models via OpenAI-compatible endpoint."""

    def __init__(
        self,
        api_key: str,
        model: str = "poolside/laguna-s-2.1-free",
        base_url: str = "https://ai-gateway.vercel.sh/v1",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> None:
        super().__init__(name="vercel_ai_gateway", model=model)
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.max_tokens = max_tokens

    async def invoke(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

            choices = data.get("choices")
            if not choices:
                raise ValueError(f"Vercel AI Gateway returned empty choices: {data}")

            content = choices[0].get("message", {}).get("content", "")
            return str(content).strip()


class ScopedLLMClient(LLMClient):
    """Scoped LLM client for a specific agent or module.

    Shares provider handlers with a parent MultiProviderLLMClient, but maintains
    its own independent active provider pointer starting at `initial_provider_idx`.
    When an active provider fails during `complete()`, it stickily shifts to the next provider
    and invokes the optional failover callback for real-time user notification.
    """

    def __init__(
        self,
        providers: list[ProviderHandler],
        initial_provider_idx: int = 0,
        scope_name: str = "default",
        on_failover: Any | None = None,
    ) -> None:
        self._providers = providers
        self._active_provider_idx = initial_provider_idx % len(providers) if providers else 0
        self.scope_name = scope_name
        self._on_failover = on_failover

    @property
    def active_provider_name(self) -> str | None:
        if not self._providers:
            return None
        return self._providers[self._active_provider_idx % len(self._providers)].name

    @property
    def active_provider_model(self) -> str | None:
        if not self._providers:
            return None
        return self._providers[self._active_provider_idx % len(self._providers)].model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        if not self._providers:
            logger.error("llm_no_providers_available", scope=self.scope_name, reason="No provider API keys configured")
            raise RuntimeError("No LLM providers are configured.")

        num_providers = len(self._providers)
        errors: list[str] = []

        for attempt in range(num_providers):
            curr_idx = self._active_provider_idx % num_providers
            provider = self._providers[curr_idx]

            try:
                result = await provider.invoke(system_prompt, user_prompt)
                logger.info(
                    "llm_success",
                    scope=self.scope_name,
                    provider=provider.name,
                    model=provider.model,
                    active_index=curr_idx,
                    response_length=len(result),
                )
                return result
            except Exception as exc:
                errors.append(f"{provider.name} ({provider.model}): {exc}")
                next_idx = (curr_idx + 1) % num_providers
                new_provider = self._providers[next_idx]

                logger.warning(
                    "llm_provider_failed_switching",
                    scope=self.scope_name,
                    failed_provider=provider.name,
                    failed_model=provider.model,
                    error=str(exc),
                    switched_to_provider=new_provider.name,
                    switched_to_model=new_provider.model,
                    attempt=attempt + 1,
                )

                if self._on_failover:
                    try:
                        self._on_failover(
                            scope_name=self.scope_name,
                            failed_provider=provider.name,
                            failed_model=provider.model,
                            error_reason=str(exc),
                            new_provider=new_provider.name,
                            new_model=new_provider.model,
                        )
                    except Exception as cb_exc:
                        logger.error("llm_failover_callback_failed", error=str(cb_exc))

                # Switch active provider index for this scope to next available model (sticky)
                self._active_provider_idx = next_idx

        logger.error(
            "llm_all_providers_failed",
            scope=self.scope_name,
            errors=errors,
            num_providers=num_providers,
        )
        raise RuntimeError(
            f"All configured LLM providers failed for {self.scope_name}. Attempted errors: {'; '.join(errors)}"
        )


class MultiProviderLLMClient(LLMClient):
    """Multi-provider LLM client with sticky failover across Gemini, Groq, and Vercel AI Gateway.

    Sticky Failover Behavior:
        Maintains an active provider index pointer (`_active_provider_idx`).
        Supports scoped clients (`get_scoped_client`) so different agents can load-balance
        across different free starting providers.
    """

    def __init__(
        self,
        gemini_api_key: str | None = None,
        gemini_model: str = "gemini-2.0-flash",
        groq_api_key: str | None = None,
        groq_model: str = "llama-3.3-70b-versatile",
        vercel_api_key: str | None = None,
        vercel_model: str = "poolside/laguna-s-2.1-free",
        vercel_base_url: str = "https://ai-gateway.vercel.sh/v1",
        temperature: float = 0.3,
        max_tokens: int = 1024,
        on_failover: Any | None = None,
    ) -> None:
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._on_failover = on_failover
        self._providers: list[ProviderHandler] = []
        self._init_providers(
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
            groq_api_key=groq_api_key,
            groq_model=groq_model,
            vercel_api_key=vercel_api_key,
            vercel_model=vercel_model,
            vercel_base_url=vercel_base_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        self._active_provider_idx: int = 0

    def _init_providers(
        self,
        gemini_api_key: str | None,
        gemini_model: str,
        groq_api_key: str | None,
        groq_model: str,
        vercel_api_key: str | None,
        vercel_model: str,
        vercel_base_url: str,
        temperature: float,
        max_tokens: int,
    ) -> None:
        providers: list[ProviderHandler] = []

        if gemini_api_key:
            providers.append(
                GeminiHandler(
                    api_key=gemini_api_key,
                    model=gemini_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            )

        if groq_api_key:
            providers.append(
                GroqHandler(
                    api_key=groq_api_key,
                    model=groq_model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            )

        if vercel_api_key:
            providers.append(
                VercelAIGatewayHandler(
                    api_key=vercel_api_key,
                    model=vercel_model,
                    base_url=vercel_base_url,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            )

        self._providers = providers

    def update_provider_credentials(
        self,
        gemini_api_key: str | None = None,
        gemini_model: str = "gemini-2.0-flash",
        groq_api_key: str | None = None,
        groq_model: str = "llama-3.3-70b-versatile",
        vercel_api_key: str | None = None,
        vercel_model: str = "poolside/laguna-s-2.1-free",
        vercel_base_url: str = "https://ai-gateway.vercel.sh/v1",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> None:
        """Dynamically update LLM provider handlers in runtime when settings change."""
        self._temperature = temperature
        self._max_tokens = max_tokens
        self._init_providers(
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
            groq_api_key=groq_api_key,
            groq_model=groq_model,
            vercel_api_key=vercel_api_key,
            vercel_model=vercel_model,
            vercel_base_url=vercel_base_url,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        self._active_provider_idx = 0
        logger.info("llm_providers_credentials_updated", num_providers=len(self._providers))

    def get_scoped_client(self, agent_name: str | None = None, offset: int | None = None) -> ScopedLLMClient:
        """Create a scoped client starting at a specific provider index for load balancing."""
        if not self._providers:
            return ScopedLLMClient(
                providers=[],
                initial_provider_idx=0,
                scope_name=agent_name or "default",
                on_failover=self._on_failover,
            )

        num = len(self._providers)
        if offset is not None:
            start_idx = offset % num
        elif agent_name:
            start_idx = abs(hash(agent_name)) % num
        else:
            start_idx = 0

        return ScopedLLMClient(
            providers=self._providers,
            initial_provider_idx=start_idx,
            scope_name=agent_name or f"scoped_offset_{start_idx}",
            on_failover=self._on_failover,
        )

    @property
    def active_provider_name(self) -> str | None:
        """Return the name of the currently active LLM provider."""
        if not self._providers:
            return None
        return self._providers[self._active_provider_idx % len(self._providers)].name

    @property
    def active_provider_model(self) -> str | None:
        """Return the model string of the currently active LLM provider."""
        if not self._providers:
            return None
        return self._providers[self._active_provider_idx % len(self._providers)].model

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Execute completion using sticky failover strategy across configured providers."""
        scoped = ScopedLLMClient(
            providers=self._providers,
            initial_provider_idx=self._active_provider_idx,
            scope_name="global",
            on_failover=self._on_failover,
        )
        res = await scoped.complete(system_prompt, user_prompt)
        self._active_provider_idx = scoped._active_provider_idx
        return res


class GeminiGroqLLMClient(MultiProviderLLMClient):
    """LangChain & Vercel AI Gateway based LLM client with Gemini, Groq, and Vercel AI Gateway.

    Maintains backward compatibility with legacy constructor signatures while extending support to
    a 3rd fallback LLM model via Vercel AI Gateway (`poolside/laguna-s-2.1-free`).
    """

    def __init__(
        self,
        gemini_api_key: str | None = None,
        gemini_model: str = "gemini-2.0-flash",
        groq_api_key: str | None = None,
        groq_model: str = "llama-3.3-70b-versatile",
        vercel_api_key: str | None = None,
        vercel_model: str = "poolside/laguna-s-2.1-free",
        vercel_base_url: str = "https://ai-gateway.vercel.sh/v1",
        temperature: float = 0.3,
        max_tokens: int = 1024,
        on_failover: Any | None = None,
    ) -> None:
        super().__init__(
            gemini_api_key=gemini_api_key,
            gemini_model=gemini_model,
            groq_api_key=groq_api_key,
            groq_model=groq_model,
            vercel_api_key=vercel_api_key,
            vercel_model=vercel_model,
            vercel_base_url=vercel_base_url,
            temperature=temperature,
            max_tokens=max_tokens,
            on_failover=on_failover,
        )


class MockLLMClient(LLMClient):
    """Deterministic mock for testing. Returns canned responses."""

    def __init__(self, default_response: str = "HOLD") -> None:
        self._default_response = default_response
        self._responses: list[str] = []
        self.call_history: list[dict[str, str]] = []

    def get_scoped_client(self, agent_name: str | None = None, offset: int | None = None) -> MockLLMClient:
        """Return self for mock scoped client calls."""
        return self

    def enqueue_response(self, response: str) -> None:
        """Queue a response to be returned on the next ``complete`` call."""
        self._responses.append(response)

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Return the next queued response, or the default."""
        self.call_history.append(
            {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
            }
        )
        if self._responses:
            return self._responses.pop(0)
        return self._default_response

