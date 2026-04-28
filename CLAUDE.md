# IT Helpdesk Triage Agent — Anthropic Hackathon Project

## Project Context

**Developer**: Jerry Bonifacio, single remote contributor  
**Organization**: Accenture (cloud/infrastructure context)  
**Build**: IT helpdesk triage agent using Claude Agent SDK  
**Timebox**: ~2 hours  
**Constraints**: 
- Synthetic data only (no real customer/client data)
- No Anthropic-customer references
- Bedrock backend exclusively (Haiku 4.5 via CLAUDE_CODE_USE_BEDROCK)

## Stack

- **Runtime**: Python 3.12+
- **Agent SDK**: claude-agent-sdk (Bedrock, Haiku 4.5) ✅ **LIVE**
- **Data validation**: Pydantic (structured I/O for all module boundaries)
- **Testing**: pytest
- **AWS**: boto3 + Bedrock backend (via Claude Code CLI bridge)

## Conventions

- **Code**: English-only (comments, variable names, logging)
- **Type hints**: Mandatory on all functions and classes
- **Structured I/O**: Pydantic models for every cross-module contract (never bare dicts)
- **Logging**: JSON-structured via Python logging, never `print()` in production code
- **Naming**: `snake_case` for files/functions, `PascalCase` for classes
- **Test/demo code only**: May use `print()` and `pprint()`

## Architecture

**Single Coordinator Agent**
- No sub-agents (scope-bound for hackathon)
- 3 custom tools:
  - `lookup_kb` — query knowledge base for common issues
  - `read_ticket_history` — fetch prior ticket context
  - `route_ticket` — determine final queue assignment
- Single output schema: `TriageDecision`
  - `priority`: P1 | P2 | P3 | P4
  - `queue`: network | security | access | general | auto_resolve
  - `confidence`: float [0.0–1.0]
  - `reasoning`: str (≤500 chars)

## Out of Scope (Declared)

- **The Bones challenge**: Full architecture deep-dive ADR (mention mandate only)
- **The Brake challenge**: HITL hook implementation (mention in mandate only)
- **The Scorecard challenge**: Full evals harness (minimal adversarial set only)
- **The Loop challenge**: Production feedback loop (no iteration framework)

## Done Definition

- ✅ 5+ synthetic tickets classified correctly
- ✅ 3+ adversarial tests passing (prompt injection, ambiguity, etc.)
- ✅ README.md complete
- ✅ presentation.html generated
- ✅ Code runs end-to-end without errors

## Related Files

- `README.md` — Team, scenario, decisions, how to run
- `decisions/` — ADR decisions (1–2 brief)
- `tests/test_bedrock_smoke.py` — Bedrock connectivity sanity check
