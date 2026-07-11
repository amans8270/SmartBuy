# Strategy Intelligence Engine

The **Strategy Intelligence Engine** determines which trading strategies are eligible to evaluate the current market environment based on a multi-factor matching and priority scoring model.

---

## Architecture & Data Flow

```mermaid
graph TD
    MRegime[Market Regime Engine] -->|RegimeChanged| Coord[Strategy Coordinator]
    MData[Market Data Engine] -->|IndicatorsCalculated| Coord
    MData -->|SnapshotCreated| Coord
    
    Coord -->|1. Load & Validate| Reg[Strategy Registry]
    Coord -->|2. Prerequisite Check| PreReq[Prerequisite Engine]
    Coord -->|3. Evaluate Conditions| Cond[Condition Evaluator]
    Coord -->|4. Score & Rank| Scoring[Scoring & Ranking Engines]
    Coord -->|5. Scan Candidates| OppEngine[Trade Opportunity Engine]
    
    OppEngine -->|TradeOpportunity| Res[Research Department / AI]
    Coord -->|Publish Events| EventBus[Event Bus / RabbitMQ]
```

---

## Component Specifications

### 1. StrategyCoordinator
The central orchestration layer. Subscribes to regime, quality, and snapshot events, aggregates indicators/metrics context, runs the filtering/scoring/ranking pipeline, caches outputs, and triggers candidate opportunity scanning.

### 2. StrategyRegistry & Loader
Manages dynamic registration and hot-reloading of strategies directly from database config tables. Seeds 15 core built-in strategies upon initial boot.

### 3. PrerequisiteEngine & Filters
Filters out strategies that do not meet strict baseline constraints:
- **SessionFilter:** Indian Standard Time (IST) sessions (Opening, Morning Trend, Mid-Session, Lunch, Afternoon, Closing, Expiry).
- **MarketFilter:** Regime (Trending, Range, Reversal) and trend strength compatibility.
- **ConfidenceFilter:** Minimum market quality, consensus confidence, liquidity grade, and volatility level.

### 4. Scoring & Ranking Engines
- **ScoringEngine:** Computes a match score (0-100) using a weighted matrix (Regime: 25%, Trend: 20%, Liquidity: 20%, Volatility: 15%, Quality: 10%, Options Flow: 10%).
- **RankingEngine:** Sorts eligible strategies using `(Score DESC, Priority ASC)`.

### 5. Trade Opportunity Engine
Translates abstract ranked strategies into concrete candidates (e.g., `NIFTY 24100 CE VWAP Bounce Candidate`) by matching live underlying prices against options chain contracts.

---

## Database ER Diagram

```mermaid
erDiagram
    strategy_registry {
        uuid strategy_id PK
        string name
        string version
        text description
        json supported_instruments
        json supported_timeframes
        json supported_market_regimes
        json entry_conditions
        json exit_conditions
        float min_market_quality
        float min_confidence
        float min_liquidity
        float min_trend_strength
        json allowed_sessions
        string risk_profile
        integer priority
        string status
        integer configuration_version
        datetime updated_at
    }

    strategy_versions {
        uuid version_id PK
        uuid strategy_id
        string version
        json rules_snapshot
        datetime created_at
    }

    strategy_configuration {
        uuid config_id PK
        uuid strategy_id UNIQUE
        json parameters
        datetime updated_at
    }

    strategy_evaluations {
        uuid evaluation_id PK
        uuid strategy_id
        string strategy_name
        boolean eligible
        float score
        json reasons
        datetime timestamp
    }

    strategy_rankings {
        uuid ranking_id PK
        json rankings
        datetime timestamp
    }

    strategy_events {
        uuid event_id PK
        string event_type
        json payload
        datetime timestamp
    }
```

---

## Strategy Lifecycle State Machine

```mermaid
state-diagram-v2
    [*] --> Seeded: Registry Boot
    Seeded --> Enabled: Status = ENABLED
    Seeded --> Disabled: Status = DISABLED
    
    Enabled --> Evaluating: Regime/Indicators Tick
    Evaluating --> Eligible: All Filters PASS
    Evaluating --> Rejected: Prerequisites FAIL
    
    Eligible --> OpportunityScanned: Opportunity Engine Scan
    OpportunityScanned --> AIResearch: Forward Candidate
```

---

## Event Flows

### Consumed Events
- `RegimeChanged`
- `IndicatorsCalculated`
- `MarketQualityUpdated`
- `SnapshotCreated`

### Published Events
- `StrategiesEvaluated`
- `StrategyEligible`
- `StrategyRejected`
- `StrategyRankingUpdated`
- `EligibleStrategyListCreated`

---

## Configuration Guide

Strategies are configured in JSON format. The following is an example specification for the **VWAP Bounce** playbook:

```json
{
  "strategy_id": "22222222-2222-2222-2222-222222222222",
  "name": "VWAP Bounce",
  "version": "1.0.0",
  "description": "LTP bounces above VWAP with RSI not overbought (< 70).",
  "supported_instruments": ["NIFTY", "BANKNIFTY"],
  "supported_timeframes": ["1M", "5M"],
  "supported_market_regimes": ["TRENDING_BULLISH", "TRENDING_UP"],
  "min_market_quality": 85.0,
  "min_confidence": 70.0,
  "min_liquidity": 80.0,
  "min_trend_strength": 0.0,
  "allowed_sessions": ["MORNING_TREND", "AFTERNOON"],
  "risk_profile": "LOW",
  "priority": 2,
  "status": "ENABLED",
  "entry_conditions": [
    {
      "type": "indicator",
      "indicator": "LTP",
      "operator": "CROSSES_ABOVE",
      "value": "VWAP"
    },
    {
      "type": "indicator",
      "indicator": "RSI_14",
      "operator": "LT",
      "value": 70.0
    }
  ]
}
```
