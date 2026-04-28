# ADR-002: Pydantic Models for All Module I/O

## Status
Decided (convention)

## Context
Need clear, type-safe contracts between modules. Prevents silent bugs from dict key typos.

## Decision
All cross-module I/O uses Pydantic models (never bare dicts).
- TicketData
- TriageDecision
- KBLookupResult
- HistoryContext

## Rationale
- Runtime validation
- IDE autocomplete
- Easy JSON serialization for logging/debug
- Self-documenting

## Consequences
- Slight overhead on model definition
- Stricter type checking (catches errors earlier)
