"""Debate Report Builder."""

from datetime import datetime, UTC
from uuid import uuid4
from typing import List

from backend.app.modules.debate_engine.domain.entities import (
    DebateReport, BullCase, BearCase, RiskCase, CounterEvidence, DebateConsensus
)


class DebateReportBuilder:
    """Builds finalized, immutable DebateReport entities."""

    def build_report(
        self,
        bull_case: BullCase,
        bear_case: BearCase,
        risk_case: RiskCase,
        counter_evidence: List[CounterEvidence],
        consensus: DebateConsensus,
    ) -> DebateReport:
        """Coalesce constituents into a frozen DebateReport."""
        return DebateReport(
            debate_id=uuid4(),
            bull_case=bull_case,
            bear_case=bear_case,
            risk_case=risk_case,
            counter_evidence=counter_evidence,
            consensus=consensus,
            timestamp=datetime.now(UTC),
        )
