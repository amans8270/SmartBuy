"""Research Report Builder."""

from datetime import datetime, UTC
from uuid import uuid4, UUID
from typing import List, Dict, Any

from backend.app.modules.research.domain.entities import ResearchReport, Evidence, EvidenceGraph


class ResearchReportBuilder:
    """Compiles individual findings, relationship networks, and audit trails into a finalized immutable ResearchReport."""

    def build_report(
        self,
        opportunity_id: UUID,
        selected_agents: List[str],
        graph: EvidenceGraph,
        supporting_evidence: List[Evidence],
        resolution_results: Dict[str, Any],
    ) -> ResearchReport:
        """Coalesce constituents to return the ResearchReport entity."""
        # 1. Compile summary text detailing evidence consensus without trade recommendations
        findings_summary = []
        for ev in supporting_evidence:
            findings_summary.append(f"{ev.agent} reported '{ev.finding}' ({ev.confidence:.1f}% confidence).")

        summary = (
            f"Multi-agent research session compiled for opportunity {opportunity_id}.\n"
            f"Consensus based on {len(supporting_evidence)} active research agents. "
            f"Consensus findings:\n" + "\n".join(findings_summary) + "\n"
            f"Contradictions detected: {len(resolution_results.get('contradictions', []))}. "
            f"Missing fields: {len(resolution_results.get('missing_evidence', []))}."
        )

        return ResearchReport(
            report_id=uuid4(),
            opportunity_id=opportunity_id,
            selected_agents=selected_agents,
            evidence_graph=graph,
            supporting_evidence=supporting_evidence,
            contradictions=resolution_results.get("contradictions", []),
            missing_evidence=resolution_results.get("missing_evidence", []),
            overall_research_confidence=resolution_results.get("overall_research_confidence", 80.0),
            summary=summary,
            created_at=datetime.now(UTC),
        )
