# Decision Department

The **Decision Department** is the central quantitative gatekeeper responsible for converting analytical research reports, options flows, and adversarial debate verdicts into a structured trade recommendation (`BUY`, `SELL`, `WAIT`, `REJECT`). 

It enforces strict boundaries, never executing orders or connecting to broker APIs directly.

---

## Architecture Diagrams

### 1. Component Diagram

```mermaid
graph TD
    Debate[Debate Completed Event] -->|Trigger| Coord[Decision Coordinator / DecisionCoordinator]
    
    Coord -->|1. Validate Preconditions| Validator[Decision Validator / DecisionValidator]
    Coord -->|2. Merge Evidence Scores| ScoreEngine[Evidence Scoring Engine]
    Coord -->|3. Estimate Win Probability| ProbEngine[Historical Probability Engine]
    Coord -->|4. Assess Trade Quality Grade| QualityEngine[Trade Quality Engine]
    Coord -->|5. Resolve Recommendation Details| RecEngine[Recommendation Engine]
    Coord -->|6. Formulate Explanations| Explanation[Explanation Generator]
    Coord -->|7. Build Report Structure| Builder[Decision Report Builder]
    
    Coord -->|Cache report & latest| Redis[Redis Cache]
    Coord -->|Persist session logs| Repo[Decision DB Repository]
    Coord -->|Publish events| Publisher[RabbitMQ Event Publisher]
```

### 2. Decision Flow Execution

```mermaid
graph TD
    Start[DebateCompleted Trigger] --> Preconditions{Validator checks Research & Debate 완료?}
    Preconditions -->|No| Fail[Abort session & mark status FAILED]
    Preconditions -->|Yes| Session[Session created with status VALIDATING]
    
    Session --> Score[ScoringEngine calculates evidence_score]
    Score --> Quality[QualityEngine determines Grade A+ to D or REJECT]
    Quality --> Prob[ProbabilityEngine estimates win_probability & expected_rr]
    
    Prob --> Rec[RecommendationEngine maps BUY / SELL / WAIT / REJECT]
    Rec --> Expl[ExplanationGenerator drafts bulleted reasons]
    Expl --> Builder[ReportBuilder structures DecisionReport]
    
    Builder --> Persist[Persist session metrics & history to DB]
    Persist --> Cache[Cache session and latest recommendation in Redis]
    Cache --> Publish[Publish RecommendationCreated & DecisionCompleted events]
```

### 3. State Machine

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> VALIDATING: DebateCompleted trigger received
    VALIDATING --> SCORING: Preconditions validated
    VALIDATING --> FAILED: Missing research/debate data
    SCORING --> RECOMMENDING: EvidenceScore calculated
    RECOMMENDING --> EXPLAINING: Rec details mapped
    EXPLAINING --> COMPLETED: Explanations generated & Saved
    EXPLAINING --> FAILED: Validation Exception
    COMPLETED --> [*]
    FAILED --> [*]
```

---

## Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant EventBus as RabbitMQ
    participant Coord as DecisionCoordinator
    participant Engines as Sub-Engines & Validators
    participant Cache as DecisionCache
    participant Repo as DecisionRepository
    
    EventBus->>Coord: on_debate_completed(DebateCompleted)
    Coord->>Repo: save_session(session_id, VALIDATING)
    Coord->>Engines: validate_preconditions(inputs)
    
    Coord->>Engines: calculate_evidence_score()
    Engines-->>Coord: return evidence_score
    Coord->>Engines: determine_quality()
    Engines-->>Coord: return TradeQuality Grade
    Coord->>Engines: estimate_probability()
    Engines-->>Coord: return win_probability, expected_rr
    
    Coord->>Engines: generate_recommendation()
    Engines-->>Coord: return Direction, Strike, entry, SL/Target suggestions
    Coord->>Engines: generate_explanation()
    Engines-->>Coord: return reasoning reasons list
    
    Coord->>Repo: save_decision_report(report)
    Coord->>Cache: cache_latest_recommendation(report)
    Coord->>Repo: update_session_status(COMPLETED)
    Coord->>EventBus: publish(RecommendationCreated & DecisionCompleted)
```

---

## API Documentation

The Decision Department exposes read-only endpoints:

- **`GET /decision/current-decision`**: Retrieves the latest cached decision report payload.
- **`GET /decision/statistics`**: Retrieves aggregated decision stats (BUY/SELL/WAIT/REJECT counts).
- **`GET /decision/recommendations`**: Fetch history log records for all past recommendations.
- **`GET /decision/decision-history`**: Detailed history log records for all past decisions.
- **`WS /decision/ws/{session_id}`**: Live websocket broadcast streaming real-time trade recommendation events.
