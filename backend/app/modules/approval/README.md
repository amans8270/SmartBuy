# Trading Approval Workflow Engine

This module is responsible for the final manual approval process before any live order can be submitted to the broker. It enforces the user's trading authority and implements the **Single Trade Rule**.

No trade shall ever be executed without an approved workflow session.

## Purpose

The Trading Approval Workflow Engine creates a secure, time-bound approval session after the Risk Department approves a trade recommendation. The engine then waits for the trader to either **Approve**, **Reject**, or **Ignore** (timeout).

Only an approved workflow may transition to the Execution Department.

## Folder Structure

```
approval/
├── api/          # HTTP REST API routers
├── domain/       # Immutable domain entities and exception models
├── dto/          # Data Transfer Objects mapping for the UI contract
├── events/       # Event handlers and subscribers
├── health/       # Health checks and status probes
├── repositories/ # Database persistence layer
├── cache/        # Redis cache manager for state, locks, and timeouts
├── tasks/        # Background loop tasks
├── validators/   # Pre-approval condition validator
├── workflow/     # TradeCardBuilder pipeline
└── tests/        # Pytest unit, integration, and concurrency tests
```
