"""LLM client abstraction using LangChain with Gemini primary and Groq fallback."""

from __future__ import annotations

import abc
from typing import Any

import structlog
from langchain_core.messages import HumanMessage, SystemMessage

logger = structlog.get_logger(__name__)


class LLMClient(abc.ABC):
    """Abstract LLM client interface.

    All LLM interactions in SmartBuy go through this interface,
    allowing swappable backends (Gemini, Groq, Mock).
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


class GeminiGroqLLMClient(LLMClient):
    """LangChain-based LLM client with Google Gemini primary and Groq fallback.

    Uses ``langchain-google-genai`` for Gemini and ``langchain-groq`` for the
    fallback path.  Both are lazily initialised on first call so that import
    errors surface only when actually used.
    """

    def __init__(
        self,
        gemini_api_key: str,
        gemini_model: str = "gemini-2.0-flash",
        groq_api_key: str | None = None,
        groq_model: str = "llama-3.3-70b-versatile",
        temperature: float = 0.3,
        max_tokens: int = 1024,
    ) -> None:
        self._gemini_api_key = gemini_api_key
        self._gemini_model = gemini_model
        self._groq_api_key = groq_api_key
        self._groq_model = groq_model
        self._temperature = temperature
        self._max_tokens = max_tokens

        # Lazy-init fields
        self._gemini_llm: Any | None = None
        self._groq_llm: Any | None = None

    def _get_gemini(self) -> Any:
        """Lazily initialise the Gemini LLM."""
        if self._gemini_llm is None:
            from langchain_google_genai import ChatGoogleGenerativeAI

            self._gemini_llm = ChatGoogleGenerativeAI(
                model=self._gemini_model,
                google_api_key=self._gemini_api_key,
                temperature=self._temperature,
                max_output_tokens=self._max_tokens,
            )
        return self._gemini_llm

    def _get_groq(self) -> Any | None:
        """Lazily initialise the Groq LLM (fallback)."""
        if self._groq_llm is None and self._groq_api_key:
            from langchain_groq import ChatGroq

            self._groq_llm = ChatGroq(
                model=self._groq_model,
                groq_api_key=self._groq_api_key,
                temperature=self._temperature,
                max_tokens=self._max_tokens,
            )
        return self._groq_llm

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Call Gemini; on failure, fall back to Groq."""
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]

        # --- Primary: Gemini ---
        try:
            gemini = self._get_gemini()
            response = await gemini.ainvoke(messages)
            result = str(response.content).strip()
            logger.debug(
                "llm_gemini_success",
                model=self._gemini_model,
                response_length=len(result),
            )
            return result
        except Exception as gemini_exc:
            logger.warning(
                "llm_gemini_failed_falling_back",
                model=self._gemini_model,
                error=str(gemini_exc),
            )

        # --- Fallback: Groq ---
        groq = self._get_groq()
        if groq is None:
            logger.error("llm_no_fallback_available", reason="Groq API key not configured")
            raise RuntimeError(
                f"Gemini LLM failed and no Groq fallback is configured: {gemini_exc}"  # noqa: F821
            )

        try:
            response = await groq.ainvoke(messages)
            result = str(response.content).strip()
            logger.info(
                "llm_groq_fallback_success",
                model=self._groq_model,
                response_length=len(result),
            )
            return result
        except Exception as groq_exc:
            logger.error(
                "llm_both_providers_failed",
                gemini_error=str(gemini_exc),  # noqa: F821
                groq_error=str(groq_exc),
            )
            raise RuntimeError(
                f"Both Gemini and Groq LLMs failed. Gemini: {gemini_exc}, Groq: {groq_exc}"  # noqa: F821
            ) from groq_exc


class MockLLMClient(LLMClient):
    """Deterministic mock for testing.  Returns canned responses."""

    def __init__(self, default_response: str = "HOLD") -> None:
        self._default_response = default_response
        self._responses: list[str] = []
        self.call_history: list[dict[str, str]] = []

    def enqueue_response(self, response: str) -> None:
        """Queue a response to be returned on the next ``complete`` call."""
        self._responses.append(response)

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Return the next queued response, or the default."""
        self.call_history.append({
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
        })
        if self._responses:
            return self._responses.pop(0)
        return self._default_response
