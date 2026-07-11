# Research, Debate, & Decision Department Integration

The **Decision Department** consumes validated analytical reports from the preceding modules:
1. **Research Department**: Produces structured evidence and overall bias.
2. **Debate Engine**: Prevents confirmation bias by subjecting research findings to Bull, Bear, and Risk challenges.

---

## Precondition Checking

The `DecisionValidator` checks that both research completion and debate completion checks have passed before making any trading recommendation:

```
    [ResearchCompleted] ──> [DebateCompleted] ──> [Decision Started]
```

This prevents any trade setup from reaching the broker without surviving structured multi-agent adversarial examination first.
