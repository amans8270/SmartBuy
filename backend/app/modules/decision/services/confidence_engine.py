"""Confidence engine service."""

from backend.app.modules.research.domain.entities import ResearchReport


class ConfidenceEngine:
    """Calculates final trade confidence scores from research reports."""

    def calculate_confidence(self, report: ResearchReport) -> float:
        """Calculate confidence score."""
        conf = report.confidence_score
        if report.conflicting_evidence:
            conf -= len(report.conflicting_evidence) * 5.0
        return max(10.0, min(100.0, conf))
