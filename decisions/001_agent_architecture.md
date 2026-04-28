# ADR-001: Single Coordinator Agent (No Sub-Agents)

## Status
Decided (timebox constraint)

## Context
Hackathon scope (~2 hours). Multi-agent patterns add orchestration complexity.

## Decision
Use a single coordinator agent with 3 custom tools (lookup_kb, read_ticket_history, route_ticket).

## Rationale
- Fast to implement and test
- Sufficient complexity for triage use case
- Easy to extend to multi-agent post-hackathon

## Consequences
- Limited parallelization of specialist knowledge
- No per-domain expert agents
- Single point of failure (mitigated by fallback queues)
