"""Base abstract class for all AI Research Agents."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
import time
import structlog

from backend.app.shared.interfaces.llm_client import LLMClient
from backend.app.modules.research.domain.entities import Evidence
from backend.app.modules.research.domain.enums import AgentImportance
from backend.app.modules.research.domain.exceptions import AgentException

logger = structlog.get_logger(__name__)


class AbstractResearchAgent(ABC):
    """Abstract base class that all specialized research AI agents must inherit and implement."""

    def __init__(self, llm_client: LLMClient, name: str) -> None:
        self.llm_client = llm_client
        self.name = name
        self._latencies: List[float] = []
        self._errors_count = 0
        self._success_count = 0

    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return the custom analytical instructions for the agent."""
        pass

    async def analyze(self, context: Dict[str, Any]) -> str:
        """Call the LLM with the context and return response text."""
        system_prompt = self.get_system_prompt()
        user_prompt = f"Opportunity context:\n{context}\nPerform institutional-grade research. Return only raw analysis findings."
        try:
            return await self.llm_client.complete(system_prompt, user_prompt)
        except Exception as exc:
            logger.error("agent_llm_completion_failed", agent=self.name, error=str(exc))
            raise AgentException(f"LLM completed failed for {self.name}: {exc}") from exc

    def validate(self, evidence: Evidence) -> None:
        """Validate structural boundaries of the generated evidence."""
        if not evidence.finding or not evidence.finding.strip():
            raise AgentException(f"Agent {self.name} returned empty finding")
        if not (0.0 <= evidence.confidence <= 100.0):
            raise AgentException(f"Agent {self.name} returned out-of-bounds confidence: {evidence.confidence}")

    def explain(self, evidence: Evidence) -> str:
        """Return a summary reasoning statement for the evidence finding."""
        return f"Agent {self.name} found '{evidence.finding}' with {evidence.confidence}% confidence due to: {evidence.reasoning}"

    async def produce_evidence(self, context: Dict[str, Any]) -> Evidence:
        """Run the complete agent pipeline: analyze, score, package, and return Evidence object."""
        start_time = time.perf_counter()
        try:
            raw_text = await self.analyze(context)
            
            # Simple parsing: extract finding & confidence dynamically or fallback to defaults
            # In institutional systems, agents extract structured tokens. We will implement robust mock parsing.
            finding = "Neutral / Unconfirmed"
            confidence = 80.0
            reasoning = raw_text

            if "bullish" in raw_text.lower():
                finding = "Bullish / Strong buying pressure"
                confidence = 90.0
            elif "bearish" in raw_text.lower():
                finding = "Bearish / Distribution signal"
                confidence = 85.0
            elif "liquidity" in raw_text.lower():
                finding = "Liquidity pool sweeps found"
                confidence = 92.0

            evidence = Evidence(
                agent=self.name,
                finding=finding,
                confidence=confidence,
                weight=1.0,
                importance=AgentImportance.MEDIUM,
                supporting_data=[context.get("instrument", "NIFTY")],
                reasoning=reasoning,
            )
            self.validate(evidence)
            
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            self._latencies.append(duration_ms)
            if len(self._latencies) > 100:
                self._latencies.pop(0)

            self._success_count += 1
            return evidence

        except Exception as exc:
            self._errors_count += 1
            logger.error("agent_evidence_generation_failed", agent=self.name, error=str(exc))
            raise AgentException(f"Evidence production failed for {self.name}: {exc}") from exc

    def health(self) -> Dict[str, Any]:
        """Return agent performance health statistics."""
        avg_latency = sum(self._latencies) / len(self._latencies) if self._latencies else 0.0
        return {
            "agent_name": self.name,
            "status": "HEALTHY" if self._errors_count == 0 else "DEGRADED",
            "average_latency_ms": avg_latency,
            "success_count": self._success_count,
            "error_count": self._errors_count,
        }
