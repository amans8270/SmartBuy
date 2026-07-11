# Market Regime Engine

The **Market Regime Engine** is the classification backbone of SmartBuy. It determines the current market environment deterministically by utilizing a multi-factor consensus mechanism across 7 specialized classifiers, feeding into a consolidated classification consensus.

It does **not** generate buy/sell signals, execute trades, or run qualitative AI reasoning; it solely answers:
> *"What kind of market environment are we trading in right now?"*

---

## Component Diagram

```mermaid
graph TD
    MarketSnapshot[Market Snapshot / Candles] --> RegimeCoordinator
    LatestIndicators[Latest Indicators] --> RegimeCoordinator
    OptionChain[Option Chain & Greeks] --> RegimeCoordinator
    
    subgraph Classifiers [7 Multi-Factor Classifiers]
        RegimeCoordinator --> TrendClassifier
        RegimeCoordinator --> VolatilityClassifier
        RegimeCoordinator --> LiquidityClassifier
        RegimeCoordinator --> StructureClassifier
        RegimeCoordinator --> OptionFlowClassifier
        RegimeCoordinator --> SessionClassifier
        RegimeCoordinator --> MarketQualityClassifier
    end
    
    subgraph Processing [Resolution Engines]
        TrendClassifier --> ConsensusEngine
        VolatilityClassifier --> ConsensusEngine
        StructureClassifier --> ConsensusEngine
        SessionClassifier --> ConsensusEngine
        
        TrendClassifier --> ConfidenceEngine
        VolatilityClassifier --> ConfidenceEngine
        LiquidityClassifier --> ConfidenceEngine
        StructureClassifier --> ConfidenceEngine
        OptionFlowClassifier --> ConfidenceEngine
        
        ConsensusEngine --> RegimeValidator
        ConfidenceEngine --> RegimeValidator
    end
    
    RegimeValidator --> FinalRegime[MarketRegimeResult]
    FinalRegime --> DB[PostgreSQL save_result]
    FinalRegime --> Redis[Redis Cache]
    FinalRegime --> EventBus[EventPublisher / RabbitMQ]
```

---

## State Machine (Regime Transitions)

```mermaid
stateDiagram-v2
    [*] --> RANGE_BOUND
    RANGE_BOUND --> TRENDING_BULLISH : Strong Bullish Momentum & ADX > 25
    RANGE_BOUND --> TRENDING_BEARISH : Strong Bearish Momentum & ADX > 25
    TRENDING_BULLISH --> RANGE_BOUND : Momentum Stalls / ADX < 20
    TRENDING_BEARISH --> RANGE_BOUND : Momentum Stalls / ADX < 20
    
    RANGE_BOUND --> BREAKOUT : Price > BB Upper & High Vol
    RANGE_BOUND --> BREAKDOWN : Price < BB Lower & High Vol
    
    BREAKOUT --> HIGH_VOLATILITY : ATR Ratio > 1.5
    BREAKDOWN --> HIGH_VOLATILITY : ATR Ratio > 1.5
    
    HIGH_VOLATILITY --> RANGE_BOUND : ATR Ratio Cools Down < 1.0
    
    TRENDING_BULLISH --> REVERSAL : CHOCH Bearish Break
    TRENDING_BEARISH --> REVERSAL : CHOCH Bullish Break
    REVERSAL --> RANGE_BOUND
```

---

## Sequence Diagram (Pipeline Execution)

```mermaid
sequenceDiagram
    autonumber
    actor Trigger as Event / API
    participant RC as RegimeCoordinator
    participant CL as Classifiers
    participant CE as ConsensusEngine
    participant CONF as ConfidenceEngine
    participant VAL as RegimeValidator
    participant RP as RegimePublisher
    participant REPO as RegimeRepository
    participant CA as RegimeCache

    Trigger->>RC: analyze_regime(symbol, timeframe)
    RC->>RC: fetch candles & indicators
    RC->>CL: run 7 classifiers in parallel
    CL-->>RC: return votes & signals
    RC->>CE: resolve(trend, vol, struct, session)
    CE-->>RC: primary regime
    RC->>CONF: compute(all classifier results)
    CONF-->>RC: confidence score
    RC->>VAL: validate_result(result)
    VAL-->>RC: verified
    RC->>REPO: save_result(result)
    RC->>CA: set(result)
    RC->>RP: publish_regime_result(result)
    RC-->>Trigger: MarketRegimeResult
```

---

## Entity Relationship (ER) Diagram

```mermaid
erDiagram
    market_regimes {
        uuid regime_id PK
        string symbol
        string timeframe
        string regime
        float confidence
        string quality
        string risk
        string trend_strength
        datetime timestamp
        jsonb metadata
    }
    regime_history {
        uuid history_id PK
        string symbol
        string timeframe
        string old_regime
        string new_regime
        float confidence
        datetime timestamp
    }
    regime_confidence {
        uuid confidence_id PK
        string symbol
        string timeframe
        float confidence
        datetime timestamp
    }
    regime_events {
        uuid event_id PK
        string symbol
        string timeframe
        string event_type
        jsonb payload
        datetime timestamp
    }
    market_quality_history {
        uuid quality_id PK
        string symbol
        string timeframe
        float score
        string grade
        datetime timestamp
    }

    market_regimes ||--o{ regime_history : tracks
    market_regimes ||--o{ regime_confidence : logs
    market_regimes ||--o{ regime_events : audits
    market_regimes ||--o{ market_quality_history : monitors
```

---

## Dependency Graph

- **Upstream Dependencies:**
  - `IndicatorEngineService`: Supplies baseline technical indicator values.
  - `MarketDataService`: Supplies option chains & Greeks.
  - `CandleRepository`: Supplies historical OHLCV data.
- **Downstream Consumers:**
  - `StrategyEngine`: Selects playbooks (e.g. VWAP Bounce on trending bullish; Mean Reversion on range).
  - `RiskEngine`: Adjusts risk limits based on risk grade & volatility level.
  - `PositionManager`: Dictates stop-loss tightening on high volatility.
  - `LearningEngine`: Tags historical trade outcomes with the active regime context.
