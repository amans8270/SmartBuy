# Trade Opportunity Engine - Architecture

This document describes the architectural specifications, sequence processes, event flows, and schema structures of the **Trade Opportunity Engine (TOE)**.

---

## 1. Unified Opportunity Context

The TOE maintains a unified scanning context comprising the latest market snapshot metrics, computed technical indicator signals, options chain PCR values, composite quality metrics, and strategies active status.

## 2. Dynamic Detector Architecture

To ensure high reliability and isolation, the TOE utilizes 8 independent, asynchronous detectors that inherit from the common base `OpportunityDetector` interface:

1. `VWAPDetector`: Pinpoints price reversion interactions within 0.1% of the VWAP line.
2. `BreakoutDetector`: Signals range breakouts/breakdowns near candle highs/lows.
3. `EMAPullbackDetector`: Triggers when price pulls back to the 20-period Exponential Moving Average.
4. `VolumeSpikeDetector`: Monitors sudden volume spikes >= 2.5x the average volume MA.
5. `OIDetector`: Evaluates significant PCR movements (>= 0.15 change).
6. `LiquidityDetector`: Identifies liquidity sweep conditions when liquidity score falls below 40.0.
7. `TrendDetector`: Filters continuation signals when macro trend ADX >= 35.0.
8. `VolatilityDetector`: Triggers during Implied Volatility expansions (ATR ratio >= 1.8).

---

## 3. Lifecycle Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant Engine as OpportunityCoordinator
    participant Scanner as OpportunityScanner
    participant Filter as SignalFilter
    participant Scorer as QualityScorer
    participant Dup as DuplicateDetector
    participant Priority as PriorityEngine
    participant Validator as OpportunityValidator
    
    Engine->>Scanner: scan(symbol, market_data)
    Scanner-->>Engine: return raw candidate dicts
    
    loop For each candidate
        Engine->>Filter: is_eligible()
        Filter-->>Engine: return Eligible (True/False)
        alt Eligible is True
            Engine->>Scorer: compute()
            Scorer-->>Engine: return Score (0-100)
            
            Engine->>Dup: check_and_update()
            Dup-->>Engine: return Unique (True/False)
            
            alt Unique is True
                Engine->>Priority: assign(score)
                Priority-->>Engine: return Priority Tier (1-3)
                
                alt Priority != DISCARDED
                    Engine->>Validator: validate()
                    Validator-->>Engine: validated successfully
                    Engine->>Engine: Instantiate & Publish TradeOpportunity
                end
            end
        end
    end
```

---

## 4. Database Schema Mappings

The TOE creates 5 core SQLAlchemy database tables to maintain dynamic audit trails and state configurations:

- **`trade_opportunities`**: Holds active trade opportunity records.
- **`opportunity_history`**: Lifecycle state transition audit trail.
- **`opportunity_events`**: Detailed audit logs of system trigger events.
- **`opportunity_scores`**: Granular breakdown of composite scoring variables.
- **`opportunity_archive`**: Historical archive database for retrospective backtesting.
