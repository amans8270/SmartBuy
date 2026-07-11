# Trade Opportunity Engine (TOE)

The **Trade Opportunity Engine (TOE)** transforms continuous real-time market feeds into structured opportunity candidates (e.g. `NIFTY 24100 CE VWAP Bounce Candidate`) for downstream AI Research analysis, serving as the system's gatekeeper against continuous full-market scanning overhead.

---

## Architecture Diagrams

### 1. Component Diagram

```mermaid
graph TD
    MRegime[Market Regime Engine] -->|RegimeChanged| Coord[Opportunity Coordinator]
    MData[Market Data Engine] -->|IndicatorsCalculated| Coord
    MData -->|SnapshotCreated| Coord
    StratEngine[Strategy Engine] -->|StrategiesEvaluated| Coord
    
    Coord -->|1. Run Scan| Scanner[Opportunity Scanner]
    Scanner -->|Detect| D1[VWAP Detector]
    Scanner -->|Detect| D2[Breakout Detector]
    Scanner -->|Detect| D3[EMA Pullback Detector]
    Scanner -->|Detect| D4[Volume Spike Detector]
    
    Coord -->|2. Run Filters| SignalFilter[Signal Filter]
    Coord -->|3. Score & Rank| QualityScorer[Quality Scorer]
    Coord -->|4. Block Duplicates| DupDetector[Duplicate Detector]
    Coord -->|5. Assign Priorities| PriorityEngine[Priority Engine]
    Coord -->|6. Validate Candidate| Validator[Opportunity Validator]
    
    Coord -->|Save Active| Cache[Redis Cache]
    Coord -->|Publish| EventBus[Event Bus / RabbitMQ]
```

### 2. Opportunity Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Detected: Scanner & Detectors trigger
    Detected --> Validated: Validator PASS
    Validated --> Scored: QualityScorer compute
    Scored --> Prioritized: PriorityEngine assign (Score >= 80)
    Scored --> Discarded: Score < 80
    Prioritized --> Published: Save to cache & DB
    Published --> ResearchStarted: Priority 1 (Push to queue)
    ResearchStarted --> Archived: Research completes / End of Day
```

### 3. Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant EventBus as Event Bus
    participant Coord as Opportunity Coordinator
    participant Scanner as Opportunity Scanner
    participant Filters as Filters & Scorer
    participant Cache as Redis Cache
    participant DB as Repository DB
    participant Research as Research Department
    
    EventBus->>Coord: on_strategies_evaluated()
    Coord->>Scanner: scan(symbol, market_data)
    Scanner->>Coord: return raw candidate dicts
    loop For each candidate
        Coord->>Filters: evaluate(candidate)
        Filters-->>Coord: return verified, scored & prioritized
        Coord->>DB: save(opp)
        Coord->>Cache: set_opportunities()
        alt Priority 1 (High Priority)
            Coord->>Cache: push_high_priority(opp)
            Coord->>EventBus: publish(ResearchRequested)
            EventBus->>Research: analyze opportunity candidate
        end
    end
```

---

## Opportunity Types

The TOE implements detectors for all 15 core opportunity types:

1. **VWAP Bounce:** Reversion to the volume-weighted average price.
2. **Breakout Candidate:** Price crossing above historical range highs.
3. **Breakdown Candidate:** Price crossing below range lows.
4. **Retest Candidate:** Return to a previously broken level.
5. **Trend Continuation:** Strong directional movement (high ADX).
6. **Momentum Expansion:** Sudden sharp expansion of price speed.
7. **Range Reversal: ** Rebound off range boundaries.
8. **Liquidity Sweep:** Stop-hunts and fast price reversals.
9. **Order Block Test:** Re-entering institutional buy/sell zones.
10. **Expiry Momentum:** Expiry day trend expansions.
11. **Gap Continuation:** Price gap open continuation.
12. **Gap Reversal:** Open gap fade back to previous close.
13. **Smart Money Entry:** Order blocks mitigation and CHOCH confirmation.
14. **OI Shift:** Sudden Option open interest/PCR moves.
15. **IV Expansion:** Sudden increase in Implied Volatility (ATR ratio expansion).

---

## Scoring Specification

Opportunity Score (0–100) is computed as follows:

- **Strategy Alignment (15%):** Quality of match with active strategy conditions.
- **Market Quality (15%):** Health of overall index grade (composite score).
- **Trend Strength (15%):** Magnitude of trend continuation confirmation.
- **Liquidity (15%):** Spread tightness and order depth metrics.
- **Option Flow (10%):** PCR and option writing confirmations.
- **Volatility (10%):** Volatility expansion compatibility.
- **Volume Confirmation (10%):** Spike in volume confirmation.
- **Structural Confirmation (10%):** Market swing structures (HH/HL/LH/LL).

**Priority Assignment Tiers:**

- **Priority 1:** Score >= 95 (Immediate AI review request published)
- **Priority 2:** Score 90–95 (High priority)
- **Priority 3:** Score 80–89 (Normal priority)
- **Discarded:** Score < 80 (Rejected candidate)

---

## References

- [Architecture.md](file:///x:/smartBuy/backend/app/modules/trade_opportunity/Architecture.md)
- [test_opportunity.py](file:///x:/smartBuy/backend/app/modules/trade_opportunity/tests/test_opportunity.py)
