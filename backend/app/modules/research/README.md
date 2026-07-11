# Research Department & AI Orchestrator

The **Research Department** is a multi-agent quantitative evaluation environment that coordinates analytical findings for candidate opportunities detected by the Trade Opportunity Engine (TOE). It provides structured supporting or contradicting evidence for a candidate trade setups without making buy/sell directives, enforcing strict non-prescriptive boundaries.

---

## Architecture Diagrams

### 1. AI Orchestrator Component Diagram

```mermaid
graph TD
    TOE[Trade Opportunity Engine] -->|OpportunityCreated| Orchestrator[AI Orchestrator / AIOrchestrator]
    Orchestrator -->|1. Categorize Strategy| Analyzer[Opportunity Analyzer]
    Orchestrator -->|2. Select Agents| SelectionEngine[Agent Selection Engine]
    Orchestrator -->|3. Parallel Asynchronous Execute| Scheduler[AI Task Scheduler]
    
    Scheduler -->|Task pool| Agent1[Trend AI Agent]
    Scheduler -->|Task pool| Agent2[Momentum AI Agent]
    Scheduler -->|Task pool| Agent3[Price Action AI Agent]
    Scheduler -->|Task pool| Agent4[Volume AI Agent]
    Scheduler -->|Task pool| Agent5[Derivatives Options AI]
    Scheduler -->|Task pool| Agent6[Smart Money AI]
    Scheduler -->|Task pool| Agent7[Liquidity AI]
    Scheduler -->|Task pool| Agent8[Volatility AI]
    Scheduler -->|Task pool| Agent9[Sentiment AI]
    
    Orchestrator -->|4. Construct Graph| Aggregator[Evidence Aggregator]
    Orchestrator -->|5. Resolve Conflicts| ConflictEngine[Conflict Resolution Engine]
    Orchestrator -->|6. Compile Report| ReportBuilder[Research Report Builder]
    Orchestrator -->|7. Verify Rules| Validator[Research Validator]
    
    Orchestrator -->|Cache session| RedisCache[Redis cache]
    Orchestrator -->|Persist| Repo[SQL DB Repository]
    Orchestrator -->|Publish| EventPublisher[RabbitMQ Events Publisher]
```

### 2. Scheduler Execution Flow

```mermaid
graph TD
    Start[Workflow Triggered] --> Route[Selection Engine returns selected agents]
    Route --> Context[ContextBuilder compiles LTP/Indicators/PCR snapshot]
    Context --> Scheduler[Scheduler loops agents]
    
    Scheduler --> Task1[Spawn Agent Asynchronously]
    Task1 --> Timeout{Execution Timeout?}
    Timeout -->|Exceeded| Cancel[Cancel Agent Workflow & Log exception]
    Timeout -->|OK| Attempt{Agent execution succeeds?}
    Attempt -->|Failed| Retry{Retries < Max?}
    Retry -->|Yes| Backoff[Backoff & Retry Agent]
    Backoff --> Task1
    Retry -->|No| Fail[Log error & skip agent output]
    
    Attempt -->|Succeeds| Collect[Structure Evidence result]
    Collect --> End[Workflow completed]
```

### 3. Agent Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Idle: Agent Instantiated
    Idle --> Scheduled: TaskScheduler assigns opportunity context
    Scheduled --> Analyzing: LLM completes customized prompts
    Analyzing --> Validating: check confidence and finding fields
    Validating --> EvidenceProduced: return frozen Evidence object
    EvidenceProduced --> Degraded: exception count > 0
    EvidenceProduced --> Healthy: exception count == 0
```

---

## Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant TOE as Opportunity Coordinator
    participant Coord as AIOrchestrator
    participant Selection as Agent Selection Engine
    participant Scheduler as Task Scheduler
    participant Agents as Specialized Agents
    participant Conflict as Conflict Resolution Engine
    participant Repo as DB Repository
    
    TOE->>Coord: on_opportunity_created(OpportunityCreated)
    Coord->>Selection: select_agents(strategy, domains, stats)
    Selection-->>Coord: return optimal agents list
    Coord->>Scheduler: execute_workflow(agents, context, budget)
    par Concurrent Execution
        Scheduler->>Agents: analyze()
        Agents-->>Scheduler: return Evidence
    end
    Scheduler-->>Coord: return evidence list
    Coord->>Conflict: resolve_conflicts(evidence, graph, stats)
    Conflict-->>Coord: return resolved contradictions & overall confidence
    Coord->>Repo: save_report(ResearchReport)
    Coord->>Repo: update_session_status(COMPLETED)
```

---

## Evidence Graph Specification

The **Evidence Graph** is constructed by `EvidenceAggregator`. Rather than taking a simple mathematical average of agent confidence scores, it builds relationship nodes and linking edges:

- **Nodes (Vertices):** Map each active agent to its finding, confidence, weight, and importance.
- **Edges (Links):** Analyze findings to map link types:
  - `SUPPORTS`: Linking agents that share directional findings (e.g. Trend AI and Price Action AI are both Bullish).
  - `CONTRADICTS`: Linking agents that report opposing findings (e.g. Trend AI Bullish vs. Price Action AI Bearish).
  - `UNRELATED`: Linking agents where one or both findings are neutral/unconfirmed.

---

## References

- [Architecture.md](file:///x:/smartBuy/backend/app/modules/research/Architecture.md)
- [test_research.py](file:///x:/smartBuy/backend/app/modules/research/tests/test_research.py)
