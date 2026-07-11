"""Evidence Aggregator."""

from typing import List, Dict, Any
from backend.app.modules.research.domain.entities import Evidence, EvidenceGraph


class EvidenceAggregator:
    """Consolidates findings from multiple agents into a structured Evidence Graph of supporting/contradicting links."""

    def aggregate_evidence(self, evidence_list: List[Evidence]) -> EvidenceGraph:
        """Analyze individual agent findings to compile relation edges and nodes."""
        nodes = []
        edges = []

        # 1. Compile Nodes
        for ev in evidence_list:
            nodes.append({
                "id": ev.agent,
                "finding": ev.finding,
                "confidence": ev.confidence,
                "weight": ev.weight,
                "importance": ev.importance.value,
            })

        # 2. Build Relationship Edges (agreement or contradiction)
        for i in range(len(evidence_list)):
            for j in range(i + 1, len(evidence_list)):
                agent_a = evidence_list[i]
                agent_b = evidence_list[j]

                # Extract sentiment indicators: bullish, bearish, or neutral
                sent_a = self._get_sentiment(agent_a.finding)
                sent_b = self._get_sentiment(agent_b.finding)

                if sent_a == "NEUTRAL" or sent_b == "NEUTRAL":
                    rel_type = "UNRELATED"
                elif sent_a == sent_b:
                    rel_type = "SUPPORTS"
                else:
                    rel_type = "CONTRADICTS"

                edges.append({
                    "source": agent_a.agent,
                    "target": agent_b.agent,
                    "relation": rel_type,
                })

        return EvidenceGraph(nodes=nodes, edges=edges)

    def _get_sentiment(self, finding: str) -> str:
        f_lower = finding.lower()
        if "bullish" in f_lower:
            return "BULLISH"
        elif "bearish" in f_lower:
            return "BEARISH"
        return "NEUTRAL"
