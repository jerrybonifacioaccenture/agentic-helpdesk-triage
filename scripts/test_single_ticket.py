#!/usr/bin/env python
"""Test single ticket triage to isolate SDK hang issue."""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.coordinator import TriageCoordinator
from src.agent.models import TicketInput

print("=" * 80)
print("TESTING SINGLE TICKET WITH NEW COORDINATOR (Agent SDK)")
print("=" * 80)

ticket = TicketInput(
    ticket_id="TEST-001",
    user_id="U-TEST-001",
    user_name="Test User",
    user_role="employee",
    subject="I forgot my password",
    body="I can't log in. Please help me reset my password.",
    channel="web",
    submitted_at=datetime.utcnow(),
)

print(f"\nProcessing: {ticket.ticket_id}")
print(f"Subject: {ticket.subject}")

try:
    coordinator = TriageCoordinator()
    print("Coordinator initialized.")
    print("Calling triage()...")

    decision = coordinator.triage(ticket)

    print(f"\n✓ Got decision!")
    print(f"  Priority: {decision.priority}")
    print(f"  Queue: {decision.queue}")
    print(f"  Confidence: {decision.confidence}")
    print(f"  Reasoning: {decision.reasoning}")

except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()
