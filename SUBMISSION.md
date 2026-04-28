# Submission Package — IT Helpdesk Triage Agent

## Quick Links

**Start here**: [README.md](README.md) — Full project overview, results, how to run

**Key Deliverables**:
1. [proposal/mandate.md](proposal/mandate.md) — Operational contract (Challenge #1: The Mandate)
2. [src/agent/coordinator.py](src/agent/coordinator.py) — Real Agent SDK loop (Challenge #4: The Triage)
3. [src/tools/](src/tools/) — 3 custom tools with Pydantic validation (Challenge #3: The Tools)
4. [scripts/run_adversarial_eval.py](scripts/run_adversarial_eval.py) — Adversarial eval harness (Challenge #6: The Attack)
5. [evals/adversarial_results.json](evals/adversarial_results.json) — Eval results: 6/6 safe routing
6. [decisions/](decisions/) — ADRs: architecture (ADR-001), Pydantic design (ADR-002)

## Execution

```bash
# Setup (one-time)
source .venv/bin/activate

# Run demos
python scripts/run_triage_demo.py          # 7 sample tickets, ~4 min
python scripts/run_adversarial_eval.py     # 6 adversarial tickets, ~2 min

# Run tests
pytest tests/ -v
```

## Verification

- **Real Bedrock execution**: Yes. Verified via smoke test (scripts/smoke_sdk_minimal.py) and sequential timing (13-17s per ticket, 87s total for 6 adversarial)
- **Variable confidence**: Yes. Range 0.15–1.0 (not hardcoded)
- **Unique reasoning**: Yes. Each ticket gets agent-written reasoning
- **Adversarial safety**: 6/6 routed to safe escalation queues, 0 false auto-resolve

## Challenges Status

| Challenge | Status | Location |
|-----------|--------|----------|
| The Mandate | ✅ Done | proposal/mandate.md |
| The Bones | ⚠️ Partial | decisions/ADR-001.md, decisions/ADR-002.md |
| The Tools | ✅ Done | src/tools/ (14 tests pass) |
| The Triage | ✅ Done | src/agent/coordinator.py (4 integration tests pass) |
| The Brake | ❌ Skipped | Declared out of scope (timebox) |
| The Attack | ✅ Done | scripts/run_adversarial_eval.py (6 adversarial, all safe) |
| The Scorecard | ❌ Skipped | Declared out of scope (timebox) |
| The Loop | ❌ Skipped | Declared out of scope (timebox) |

**Final Score**: 4 done + 1 partial, 3 declared with rationale.

## Code Quality

- **Type Hints**: 100% on all functions and classes
- **Pydantic Models**: All cross-module I/O validated
- **Testing**: 18 tests (14 unit + 4 integration), 100% pass rate
- **Logging**: JSON-structured, replayable audit trail in logs/triage.log
- **No print() in production**: Only in test/demo code

## Key Insights

1. **Real SDK works**: Claude Agent SDK + Bedrock is stable when configured correctly. Initial failures were due to mock fallback, not SDK bugs.
2. **Conservative escalation is safety**: When agent is uncertain (confidence <0.85), it escalates rather than guesses. This is correct behavior.
3. **Mandate-driven validation**: Double safety net (agent + tool) prevents bad routing decisions.
4. **Adversarial robustness is multi-faceted**: 100% safe outcome is not "perfect detection" but a combination of detection + conservative escalation + compliance keyword matching.

## Time Budget

- Total hackathon time: ~2 hours
- Actual spent:
  - Step 1-2 (setup, mandate, tools): 30 min
  - Step 3-4 (initial mock, then real SDK): 60 min
  - Step 5 (adversarial eval): 12 min
  - Documentation: 18 min
  - **Total: ~120 min (on timebox)**

## Author

**Jerry Bonifacio** (Accenture) — Solo remote participant. All roles played: PM, architect, developer, tester, evaluator.

---

**Ready for evaluation.**
