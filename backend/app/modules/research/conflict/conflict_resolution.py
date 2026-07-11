"""Conflict Resolution Engine."""

from typing import List, Dict, Any, Tuple
import structlog

from backend.app.modules.research.domain.entities import Evidence, EvidenceGraph, AgentStats

logger = structlog.get_logger(__name__)


class ConflictResolutionEngine:
    """Detects contradictions, weak indicators, and missing dimensions; resolves conflicts using historical reliability."""

    def resolve_conflicts(
        self,
        evidence_list: List[Evidence],
        graph: EvidenceGraph,
        agent_stats: Dict[str, AgentStats],
        required_agents: List[str],
    ) -> Dict[str, Any]:
        """Audit the collected evidence graph and return resolved findings, contradictions, and missing items."""
        contradictions: List[str] = []
        weak_evidence: List[str] = []
        missing_evidence: List[str] = []
        
        # 1. Detect missing agents
        active_agents = {ev.agent for ev in evidence_list}
        for req in required_agents:
            if req not in active_agents:
                missing_evidence.append(req)

        # 2. Detect weak or low-quality evidence
        for ev in evidence_list:
            if ev.confidence < 60.0:
                weak_evidence.append(f"Weak evidence from {ev.agent}: {ev.finding} ({ev.confidence}%)")

        # 3. Detect and resolve contradictions
        # Let's map contradictions from the graph edges
        contradicted_pairs = []
        for edge in graph.edges:
            if edge["relation"] == "CONTRADICTS":
                contradicted_pairs.append((edge["source"], edge["target"]))

        for src, tgt in contradicted_pairs:
            # Find evidence details
            ev_src = next((ev for ev in evidence_list if ev.agent == src), None)
            ev_tgt = next((ev for ev in evidence_list if ev.agent == tgt), None)

            if ev_src and ev_tgt:
                stats_src = agent_stats.get(src, AgentStats(agent_name=src))
                stats_tgt = agent_stats.get(tgt, AgentStats(agent_name=tgt))

                # Weight = confidence * historical accuracy
                weight_src = ev_src.confidence * stats_src.accuracy
                weight_tgt = ev_tgt.confidence * stats_tgt.accuracy

                if weight_src >= weight_tgt:
                    winner, loser = src, tgt
                else:
                    winner, loser = tgt, src

                contradiction_msg = (
                    f"Conflict: {src} ({ev_src.finding}) contradicts {tgt} ({ev_tgt.finding}). "
                    f"Resolved in favor of {winner} based on weighted reliability."
                )
                contradictions.append(contradiction_msg)
                logger.info("contradiction_resolved", source=src, target=tgt, resolved_favor=winner)

        # 4. Compute overall research confidence (weighted average of active agents' confidence)
        total_weight = 0.0
        weighted_confidence_sum = 0.0
        for ev in evidence_list:
            stats = agent_stats.get(ev.agent, AgentStats(agent_name=ev.agent))
            weight = stats.accuracy * ev.weight
            total_weight += weight
            weighted_confidence_sum += ev.confidence * weight

        overall_confidence = (weighted_confidence_sum / total_weight) if total_weight > 0.0 else 0.0

        return {
            "contradictions": contradictions,
            "missing_evidence": missing_evidence,
            "weak_evidence": weak_evidence,
            "overall_research_confidence": overall_confidence,
        }
