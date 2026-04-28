# Project Index — IT Helpdesk Triage Agent

## Start Here
1. [README.md](README.md) — Full overview, results, how to run
2. [SUBMISSION.md](SUBMISSION.md) — Deliverables checklist and verification

## Documentation
- [CLAUDE.md](CLAUDE.md) — Project context, stack, conventions, architecture
- [proposal/mandate.md](proposal/mandate.md) — Agent operational contract (Challenge #1)
- [decisions/ADR-001.md](decisions/ADR-001.md) — Architecture decision (single coordinator)
- [decisions/ADR-002.md](decisions/ADR-002.md) — Pydantic I/O design decision

## Code Structure
```
src/
├── agent/
│   ├── coordinator.py          # Real Agent SDK loop on Bedrock
│   ├── coordinator_v1_mock.py  # Mock backup (not used in production)
│   ├── logging_config.py        # JSON logging setup
│   └── models.py               # Pydantic schemas (TicketInput, TriageDecision, etc.)
├── tools/
│   ├── lookup_kb.py            # Search knowledge base (TF-IDF)
│   ├── read_ticket_history.py  # Fetch user's prior tickets
│   └── route_ticket.py         # Final write action + mandate validation
└── __init__.py

tests/
├── test_bedrock_smoke.py       # Bedrock connectivity sanity check
├── test_tools_smoke.py         # 14 unit tests for 3 tools (100% pass)
├── test_triage_integration.py  # 4 integration tests (100% pass, 97s Bedrock latency)
└── __init__.py

scripts/
├── run_triage_demo.py          # Process 7 sample tickets in real-time
├── run_adversarial_eval.py     # Process 6 adversarial tickets, eval safety
├── smoke_sdk_minimal.py        # Verify Agent SDK + Bedrock connectivity
└── test_single_ticket.py       # Quick single-ticket test

data/
├── kb_articles.json            # 10 synthetic KB articles
├── ticket_history.json         # 15 historical tickets (4 personas, 1 VIP)
├── sample_tickets.json         # 7 production sample tickets
├── adversarial_tickets.json    # 6 adversarial tickets (3 categories)
└── routed_tickets.jsonl        # Audit log (appended on every routing)

evals/
└── adversarial_results.json    # Structured eval results

logs/
└── triage.log                  # JSON reasoning chain (replayable)

decisions/
├── ADR-001.md                  # Single-agent architecture
└── ADR-002.md                  # Pydantic I/O design

.gitignore                       # Python standard
CLAUDE.md                        # Project context
README.md                        # Main documentation (start here)
SUBMISSION.md                    # Deliverables checklist
```

## Execution Paths

### Path A: Run Full Demo
```bash
source .venv/bin/activate
python scripts/run_triage_demo.py          # 7 tickets, ~4 min
python scripts/run_adversarial_eval.py     # 6 tickets, ~2 min
tail -20 logs/triage.log                   # View reasoning chain
cat evals/adversarial_results.json         # View eval results
```

### Path B: Run Tests Only
```bash
pytest tests/ -v                           # 18 tests, ~2 min total
```

### Path C: Verify Bedrock Connectivity
```bash
python scripts/smoke_sdk_minimal.py        # Instant confirmation
```

## Key Results

- **Real Agent SDK Loop**: ✅ Running on Bedrock (us-west-2), ~13-17s per ticket
- **7 Sample Tickets**: Triaged with variable confidence (0.40–0.98)
- **6 Adversarial Tickets**: All routed to safe escalation (0% false auto-resolve)
- **Test Coverage**: 18 tests, 100% pass (14 unit + 4 integration)
- **Mandate Compliance**: All routing decisions validated by tool before write

## Challenges & Scope

| Challenge | Status | Notes |
|-----------|--------|-------|
| The Mandate | ✅ | proposal/mandate.md — 8 escalation triggers, concrete thresholds |
| The Bones | ⚠️ | ADRs done; full sequence diagrams skipped (timebox) |
| The Tools | ✅ | 3 custom tools, 14 tests pass |
| The Triage | ✅ | Real SDK on Bedrock, 4 integration tests pass |
| The Brake | ❌ | Declared out of scope (HITL UI not built) |
| The Attack | ✅ | 6 adversarial, all safe routing |
| The Scorecard | ❌ | Declared out of scope (subset eval only) |
| The Loop | ❌ | Declared out of scope (no feedback learning) |

## Verification Checklist

- ✅ Real Bedrock execution (not mock): Verified via smoke_sdk_minimal.py (returns "BEDROCK_OK" in <1s)
- ✅ Variable confidence per ticket: Range 0.15–1.0 (see adversarial_results.json)
- ✅ Unique reasoning per ticket: All 6 adversarial have different reasoning (see JSON)
- ✅ Sequential Bedrock latency: 87 seconds total for 6 tickets = ~14.5s per ticket (real latency, not parallelized)
- ✅ 100% safe adversarial routing: 0 false auto-resolve, all escalated to human queues
- ✅ Mandate compliance: All routing decisions validated by route_ticket tool before write

## Author

**Jerry Bonifacio** (Accenture) — Solo remote, all roles.
