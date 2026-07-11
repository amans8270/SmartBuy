# AI Debate Engine

The **AI Debate Engine** acts as a structured review gate for SmartBuy's multi-agent trading system. It receives a finalized `ResearchReport` from the Research Department and subjects it to adversarial examination by independent AI agents (Bull, Bear, Risk) before any downstream trade recommendation or execution is attempted. Its purpose is to prevent confirmation bias and challenge trade setup assumptions.

---

## Architecture Diagrams

### 1. Component Diagram

```mermaid
graph TD
    Research[Research Department] -->|ResearchCompleted| DebateCoord[Debate Coordinator / DebateCoordinator]
    
    DebateCoord -->|1. Parallel Stance Debate| Bull[Bull Case Agent]
    DebateCoord -->|1. Parallel Stance Debate| Bear[Bear Case Agent]
    DebateCoord -->|1. Parallel Stance Debate| Risk[Risk Case Agent]
    
    DebateCoord -->|2. Audit| CounterEngine[Counter Evidence Engine]
    DebateCoord -->|3. Evaluate Outcome| Consensus[Consensus Engine]
    DebateCoord -->|4. Build & Validate| Builder[Debate Report Builder / DebateValidator]
    
    DebateCoord -->|Cache summaries| Redis[Redis Cache]
    DebateCoord -->|Persist| Repo[Debate DB Repository]
    DebateCoord -->|Publish| Publisher[RabbitMQ Event Publisher]
```

### 2. Debate Execution Flow

```mermaid
graph TD
    Start[ResearchCompleted Trigger] --> Inputs[DebateValidator checks inputs]
    Inputs --> Session[Session created with status DEBATING]
    
    Session --> Agents[Concurrently gather Stance Case evaluations]
    Agents --> BullCase[BullCase Agent constructs best-case]
    Agents --> BearCase[BearCase Agent checks weaknesses & overconfidence]
    Agents --> RiskCase[RiskCase Agent audits invalidation thresholds]
    
    BullCase --> Counter[CounterEvidence Engine scans graph contradictions]
    BearCase --> Counter
    RiskCase --> Counter
    
    Counter --> Consensus[Consensus Engine resolves outcome]
    Consensus --> Validate[Validator checks case scores integrity]
    Validate --> Report[ReportBuilder structures DebateReport]
    Report --> Persist[Save cases and report to DB]
    Persist --> Cache[Cache session and summary in Redis]
    Cache --> Publish[Publish DebateCompleted event]
```

### 3. Event Flow Specification

The Debate Engine acts as a structured filter inside the event bus pipeline:

```
[ResearchCompleted] (Research module trigger)
        ↓
  [DebateStarted] (Session initialized)
        ↓
 [BullCaseCompleted] & [BearCaseCompleted] & [RiskCaseCompleted] (Stance completes)
        ↓
  [DebateCompleted] (Consensus resolved and report validated)
```

---

## Entity Relationship (ER) Diagram

```mermaid
erDiagram
    DEBATE_SESSIONS {
        uuid session_id PK
        uuid opportunity_id FK
        string status
        datetime start_time
        datetime end_time
    }
    BULL_CASES {
        uuid case_id PK
        uuid session_id FK
        float confidence
        json arguments
    }
    BEAR_CASES {
        uuid case_id PK
        uuid session_id FK
        float confidence
        json arguments
    }
    RISK_CASES {
        uuid case_id PK
        uuid session_id FK
        float confidence
        json risks
    }
    DEBATE_REPORTS {
        uuid debate_id PK
        uuid opportunity_id FK
        json bull_case
        json bear_case
        json risk_case
        json counter_evidence
        json consensus
        datetime timestamp
    }
    
    DEBATE_SESSIONS ||--o| BULL_CASES : contains
    DEBATE_SESSIONS ||--o| BEAR_CASES : contains
    DEBATE_SESSIONS ||--o| RISK_CASES : contains
    DEBATE_SESSIONS ||--|| DEBATE_REPORTS : structures
```

---

## Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant EventBus as RabbitMQ
    participant Coord as DebateCoordinator
    participant Agents as Debate Stance Agents
    participant Counter as Counter Evidence Engine
    participant Consensus as Consensus Engine
    participant Repo as DebateRepository
    
    EventBus->>Coord: on_research_completed(ResearchCompleted)
    Coord->>Coord: validate_debate_inputs()
    Coord->>Repo: save_session(session_id, DEBATING)
    
    par Concurrent Stance Debate
        Coord->>Agents: BullCaseAgent.build_bull_case()
        Agents-->>Coord: return BullCase
        Coord->>Agents: BearCaseAgent.build_bear_case()
        Agents-->>Coord: return BearCase
        Coord->>Agents: RiskCaseAgent.build_risk_case()
        Agents-->>Coord: return RiskCase
    end
    
    Coord->>Counter: compile_counter_evidence()
    Counter-->>Coord: return CounterEvidence list
    Coord->>Consensus: evaluate_consensus()
    Consensus-->>Coord: return DebateConsensus (PASSED/WEAK/FAILED)
    
    Coord->>Repo: save_debate_report(report)
    Coord->>Repo: update_session_status(COMPLETED)
    Coord->>EventBus: publish(DebateCompleted)
```

---

## References
- [Architecture.md](file:///x:/smartBuy/backend/app/modules/debate_engine/Architecture.md)
- [research.md](file:///x:/smartBuy/backend/app/modules/debate_engine/research.md)
