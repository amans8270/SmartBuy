"""AI Task Scheduler."""

import asyncio
from typing import Dict, List, Any
import structlog

from backend.app.modules.research.agents.base import AbstractResearchAgent
from backend.app.modules.research.domain.entities import Evidence
from backend.app.modules.research.domain.exceptions import SchedulerException

logger = structlog.get_logger(__name__)


class AITaskScheduler:
    """Orchestrates asynchronous execution of research agents with timeout bounds and retry limits."""

    async def execute_workflow(
        self,
        agents: List[AbstractResearchAgent],
        context: Dict[str, Any],
        timeout_seconds: float = 10.0,
        max_retries: int = 2,
    ) -> List[Evidence]:
        """Run all selected agents concurrently, enforcing timeouts and tracking success outcomes."""
        tasks = []
        for agent in agents:
            tasks.append(self._execute_agent_with_retry(agent, context, max_retries))

        try:
            # Enforce overall time budget constraint
            results = await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), timeout=timeout_seconds)
        except asyncio.TimeoutError as exc:
            logger.error("research_workflow_timed_out", timeout=timeout_seconds)
            raise SchedulerException(f"Research workflow timed out after {timeout_seconds} seconds") from exc

        evidence_list = []
        for agent, res in zip(agents, results):
            if isinstance(res, Exception):
                logger.error(
                    "research_agent_workflow_failed",
                    agent=agent.name,
                    error=str(res)
                )
            elif isinstance(res, Evidence):
                evidence_list.append(res)

        return evidence_list

    async def _execute_agent_with_retry(
        self,
        agent: AbstractResearchAgent,
        context: Dict[str, Any],
        max_retries: int,
    ) -> Evidence:
        """Run single agent with exponential backoff on recoverable exceptions."""
        attempt = 0
        while True:
            try:
                logger.debug("executing_agent_attempt", agent=agent.name, attempt=attempt)
                return await agent.produce_evidence(context)
            except Exception as exc:
                attempt += 1
                if attempt > max_retries:
                    logger.error("agent_execution_exhausted_retries", agent=agent.name, error=str(exc))
                    raise exc
                # Wait briefly before retrying
                await asyncio.sleep(0.1 * (2 ** attempt))
