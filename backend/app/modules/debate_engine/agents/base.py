"""Base class for debate agents."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
import time
import structlog

from backend.app.shared.interfaces.llm_client import LLMClient
from backend.app.modules.debate_engine.domain.exceptions import AgentDebateException

logger = structlog.get_logger(__name__)


class AbstractDebateAgent(ABC):
    """Contract and execution harness that all debate agents must implement."""

    def __init__(self, llm_client: LLMClient, name: str) -> None:
        self.llm_client = llm_client
        self.name = name
        self._latencies: List[float] = []
        self._errors_count = 0
        self._success_count = 0

    @abstractmethod
    def get_system_prompt(self) -> str:
        """System instructions for debate stance argument."""
        pass

    async def execute_debate(self, context: Dict[str, Any]) -> str:
        """Call the LLM with the context and return response text."""
        start_time = time.perf_counter()
        system_prompt = self.get_system_prompt()
        user_prompt = f"Debate context:\n{context}\nConstruct the critical debate points. Do NOT recommend trades."
        try:
            raw_text = await self.llm_client.complete(system_prompt, user_prompt)
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self._latencies.append(duration_ms)
            if len(self._latencies) > 100:
                self._latencies.pop(0)
            self._success_count += 1
            return raw_text
        except Exception as exc:
            self._errors_count += 1
            logger.error("debate_agent_llm_completion_failed", agent=self.name, error=str(exc))
            raise AgentDebateException(f"LLM debate completion failed for {self.name}: {exc}") from exc

    def health(self) -> Dict[str, Any]:
        """Telemetry diagnostics for the agent."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        return {
            "agent_name": self.name,
            "status": "HEALTHY" if self._errors_count == 0 else "DEGRADED",
            "average_latency_ms": avg_latency,
            "success_count": self._success_count,
            "error_count": self._errors_count,
        }
