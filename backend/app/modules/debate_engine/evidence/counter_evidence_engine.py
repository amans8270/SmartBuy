"""Counter Evidence Engine."""

from typing import List, Dict, Any
import structlog

from backend.app.modules.debate_engine.domain.entities import CounterEvidence

logger = structlog.get_logger(__name__)


class CounterEvidenceEngine:
    """Scans the research evidence graph to locate indicator conflicts and compile CounterEvidence."""

    def compile_counter_evidence(
        self,
        supporting_evidence: List[Dict[str, Any]],
        evidence_graph: Dict[str, Any],
    ) -> List[CounterEvidence]:
        """Audit individual agent findings to generate CounterEvidence objects for opposing states."""
        counter_list: List[CounterEvidence] = []
        
        # 1. Parse graph edges for direct contradictions
        edges = evidence_graph.get("edges", [])
        nodes = {n["id"]: n for n in evidence_graph.get("nodes", [])}

        for edge in edges:
            if edge.get("relation") == "CONTRADICTS":
                src = edge.get("source")
                tgt = edge.get("target")
                
                node_src = nodes.get(src)
                node_tgt = nodes.get(tgt)

                if node_src and node_tgt:
                    counter_list.append(
                        CounterEvidence(
                            source_dimension=node_tgt["id"],
                            original_finding=node_src.get("finding", "Unknown"),
                            counter_finding=node_tgt.get("finding", "Unknown"),
                            contradiction_level=float(node_tgt.get("confidence", 75.0)),
                        )
                    )

        # 2. Add rule-based indicators scanning if contradictions are low
        if not counter_list:
            # Fallback scan for common divergence checks in supporting evidence texts
            for ev in supporting_evidence:
                agent = ev.get("agent", "")
                finding = ev.get("finding", "").lower()
                reasoning = ev.get("reasoning", "").lower()

                if "divergence" in reasoning or "weakness" in reasoning or "exhaustion" in reasoning:
                    counter_list.append(
                        CounterEvidence(
                            source_dimension=agent,
                            original_finding="Trend Confirmation",
                            counter_finding=f"Divergence detected: {finding}",
                            contradiction_level=65.0,
                        )
                    )

        logger.info("counter_evidence_compiled", count=len(counter_list))
        return counter_list
