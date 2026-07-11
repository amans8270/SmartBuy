# Decision Department - Architecture

This document describes the architectural specifications, class structural designs, and data schema relationships for the **Decision Department**.

---

## Class Diagrams

```mermaid
classDiagram
    class DecisionCoordinator {
        +execute_evaluation(opportunity_id, research_report, debate_report, market_snapshot, market_regime, strategy, opportunity, historical_setups, mentor_context) DecisionReport
        +on_debate_completed(event)
        +on_research_completed(event)
        +on_opportunity_created(event)
    }

    class EvidenceScoringEngine {
        +calculate_evidence_score(research_confidence, debate_strength, strategy_score, market_quality, liquidity, historical_reliability) float
    }

    class HistoricalProbabilityEngine {
        +estimate_probability(strategy, market_regime, volatility_level, historical_setups) dict
    }

    class TradeQualityEngine {
        +determine_quality(evidence_score, debate_outcome) TradeQuality
    }

    class RecommendationEngine {
        +generate_recommendation(evidence_score, quality, expected_rr, opportunity, market_snapshot) dict
    }

    class ExplanationGenerator {
        +generate_explanation(recommendation, evidence_score, probability, contradictions, market_regime, mentor_context) List~str~
    }

    class DecisionValidator {
        +validate_preconditions(inputs)
        +validate_recommendation(recommendation, confidence)
    }

    class DecisionReportBuilder {
        +build_report(recommendation, confidence, quality, probability, expected_rr, reasoning, rec_details) DecisionReport
    }

    DecisionCoordinator --> EvidenceScoringEngine
    DecisionCoordinator --> HistoricalProbabilityEngine
    DecisionCoordinator --> TradeQualityEngine
    DecisionCoordinator --> RecommendationEngine
    DecisionCoordinator --> ExplanationGenerator
    DecisionCoordinator --> DecisionValidator
    DecisionCoordinator --> DecisionReportBuilder
```

---

## Database Schema Specification

The Decision Department persists active coordination, history audits, and statistics using 5 SQLAlchemy tables:

1. **`decision_sessions`**: Tracks active and completed decision evaluation loop sessions.
2. **`decision_reports`**: Stores finalized decision reports detailing recommendation, quality, and reasoning.
3. **`decision_statistics`**: Tracks historical decision counts, success logs, and metrics.
4. **`recommendation_history`**: Stores a log of all recommendations generated for auditing.
5. **`decision_events`**: Logs triggers and completed events for decision workflows.

---

## Caching Schema

The engine maintains low latency by utilizing Redis caching profiles:

- `decision:report:{opportunity_id}`: Cache decision report payload.
- `decision:latest_recommendation`: Cache latest recommendation details.
- `decision:probability:{strategy}`: Cache win probability value.
