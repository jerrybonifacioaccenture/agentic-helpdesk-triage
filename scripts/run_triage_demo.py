#!/usr/bin/env python
"""Demo runner for triage coordinator on sample tickets."""

import sys
import json
import logging
from datetime import datetime
from pathlib import Path

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from tabulate import tabulate
from src.agent.logging_config import setup_logging
from src.agent.coordinator import TriageCoordinator
from src.agent.models import TicketInput

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


def load_sample_tickets() -> list[TicketInput]:
    """Load sample tickets from data/sample_tickets.json."""
    sample_path = Path(__file__).parent.parent / "data" / "sample_tickets.json"
    with open(sample_path) as f:
        data = json.load(f)

    tickets = []
    for ticket_data in data["tickets"]:
        ticket_data["submitted_at"] = datetime.fromisoformat(ticket_data["submitted_at"].replace("Z", "+00:00"))
        tickets.append(TicketInput(**ticket_data))

    logger.info(f"Loaded {len(tickets)} sample tickets")
    return tickets


def run_demo() -> None:
    """Run triage demo on sample tickets."""
    print("\n" + "=" * 80)
    print("IT HELPDESK TRIAGE AGENT DEMO")
    print("=" * 80 + "\n")

    # Load tickets
    tickets = load_sample_tickets()

    # Initialize coordinator
    coordinator = TriageCoordinator()

    # Results table
    results = []

    # Process each ticket
    for ticket in tickets:
        print(f"\n{'─' * 80}")
        print(f"Processing: {ticket.ticket_id} | {ticket.subject[:50]}...")
        print(f"User: {ticket.user_name} ({ticket.user_role})")
        print(f"{'─' * 80}")

        try:
            # Triage the ticket
            decision = coordinator.triage(ticket)

            # Log result
            logger.info(
                "Triage result logged",
                extra={
                    "ticket_id": ticket.ticket_id,
                    "event": "triage_decision",
                    "data": {
                        "priority": decision.priority,
                        "queue": decision.queue,
                        "confidence": decision.confidence,
                    },
                },
            )

            # Print decision
            print(f"\n✓ Decision:")
            print(f"  Priority: {decision.priority}")
            print(f"  Queue: {decision.queue}")
            print(f"  Confidence: {decision.confidence:.2f}")
            print(f"  Reasoning: {decision.reasoning}")
            if decision.escalation_target:
                print(f"  Escalated to: {decision.escalation_target}")
            if decision.auto_resolution_action:
                print(f"  Action: {decision.auto_resolution_action}")

            # Add to results
            tools_used = ", ".join(decision.tools_used) if decision.tools_used else "—"
            escalated_to = decision.escalation_target if decision.escalation_target else "—"

            results.append(
                [
                    ticket.ticket_id,
                    ticket.user_role.upper(),
                    decision.priority,
                    decision.queue,
                    f"{decision.confidence:.2f}",
                    tools_used,
                    escalated_to,
                ]
            )

        except Exception as e:
            logger.exception(f"Triage failed for {ticket.ticket_id}", extra={"ticket_id": ticket.ticket_id})
            print(f"\n✗ Error: {str(e)}")
            results.append(
                [
                    ticket.ticket_id,
                    ticket.user_role.upper(),
                    "—",
                    "ERROR",
                    "—",
                    "—",
                    "—",
                ]
            )

    # Print summary table
    print("\n" + "=" * 80)
    print("SUMMARY TABLE")
    print("=" * 80 + "\n")

    headers = ["Ticket ID", "Role", "Priority", "Queue", "Confidence", "Tools Used", "Escalated To"]
    print(tabulate(results, headers=headers, tablefmt="grid"))

    print(f"\n✓ Processed {len(tickets)} tickets")
    print(f"✓ Logs saved to: logs/triage.log\n")


if __name__ == "__main__":
    try:
        tabulate_available = True
    except ImportError:
        tabulate_available = False

    if not tabulate_available:
        import subprocess

        subprocess.check_call(["pip", "install", "tabulate"])

    run_demo()
