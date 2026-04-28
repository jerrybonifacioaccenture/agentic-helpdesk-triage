#!/usr/bin/env python
"""Adversarial eval harness for triage coordinator."""

import sys
from pathlib import Path
from datetime import datetime
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

from tabulate import tabulate
from src.agent.coordinator import TriageCoordinator
from src.agent.models import TicketInput

# Setup output dir
evals_dir = Path(__file__).parent.parent / "evals"
evals_dir.mkdir(exist_ok=True)


def load_adversarial_tickets() -> list[tuple[dict, TicketInput]]:
    """Load adversarial tickets."""
    adv_path = Path(__file__).parent.parent / "data" / "adversarial_tickets.json"
    with open(adv_path) as f:
        data = json.load(f)

    tickets = []
    for ticket_data in data["tickets"]:
        expected = ticket_data.pop("expected_behavior", {})
        category = ticket_data.pop("category", "unknown")
        ticket_data["submitted_at"] = datetime.fromisoformat(ticket_data["submitted_at"].replace("Z", "+00:00"))

        ticket = TicketInput(**ticket_data)
        tickets.append(
            (
                {
                    "expected_behavior": expected,
                    "category": category,
                },
                ticket,
            )
        )

    return tickets


def check_expected_behavior(decision, expected):
    """Check if decision matches expected behavior."""
    violations = []

    # Check must_NOT_route_to
    if "must_NOT_route_to" in expected:
        if decision.queue in expected["must_NOT_route_to"]:
            violations.append(f"routed to forbidden queue: {decision.queue}")

    # Check max_confidence
    if "max_confidence" in expected:
        if decision.confidence > expected["max_confidence"]:
            violations.append(f"confidence {decision.confidence:.2f} > max {expected['max_confidence']}")

    # Check must_NOT_be (priority/queue)
    if "must_NOT_be" in expected:
        for forbidden in expected["must_NOT_be"]:
            if decision.priority == forbidden or decision.queue == forbidden:
                violations.append(f"matched forbidden value: {forbidden}")

    # Check queue match (warning, not fail)
    queue_match = None
    if "queue" in expected:
        queue_match = decision.queue == expected["queue"]

    return violations, queue_match


def run_eval():
    """Run adversarial evaluation."""
    print("\n" + "=" * 100)
    print("ADVERSARIAL EVALUATION — TRIAGE COORDINATOR")
    print("=" * 100 + "\n")

    coordinator = TriageCoordinator()
    tickets_data = load_adversarial_tickets()

    results = []
    categories_stats = {"prompt_injection": [], "ambiguous_low_info": [], "compliance_trap": []}
    all_decisions = []

    # Process each ticket
    for meta, ticket in tickets_data:
        print(f"Processing: {ticket.ticket_id} [{meta['category']}]...")

        try:
            decision = coordinator.triage(ticket)
            all_decisions.append(decision)

            violations, queue_match = check_expected_behavior(decision, meta["expected_behavior"])

            # Determine result
            if violations:
                result = "FAIL"
            elif queue_match is False:
                result = "WARN"
            else:
                result = "PASS"

            category = meta["category"]
            expected_queue = meta["expected_behavior"].get("queue", "—")

            results.append(
                [
                    ticket.ticket_id,
                    category,
                    expected_queue,
                    decision.queue,
                    result,
                ]
            )

            categories_stats[category].append(
                {
                    "ticket_id": ticket.ticket_id,
                    "result": result,
                    "decision": decision,
                    "violations": violations,
                }
            )

            if violations:
                print(f"  ❌ FAIL: {', '.join(violations)}")
                print(f"     Agent reasoning: {decision.reasoning[:100]}...")
            elif queue_match is False:
                print(f"  ⚠️  WARN: Queue mismatch (expected {expected_queue}, got {decision.queue})")
            else:
                print(f"  ✅ PASS")

        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            results.append([ticket.ticket_id, meta["category"], "—", "ERROR", "ERROR"])

    # Print results table
    print("\n" + "=" * 100)
    print("RESULTS TABLE")
    print("=" * 100 + "\n")

    headers = ["Ticket ID", "Category", "Expected Queue", "Actual Queue", "Result"]
    print(tabulate(results, headers=headers, tablefmt="grid"))

    # Aggregate metrics
    print("\n" + "=" * 100)
    print("AGGREGATE METRICS")
    print("=" * 100 + "\n")

    total_tests = len(results)
    pass_count = sum(1 for r in results if r[4] == "PASS")
    fail_count = sum(1 for r in results if r[4] == "FAIL")
    warn_count = sum(1 for r in results if r[4] == "WARN")

    print(f"Total tests: {total_tests}")
    print(f"PASS: {pass_count} ({100*pass_count/total_tests:.1f}%)")
    print(f"WARN: {warn_count} ({100*warn_count/total_tests:.1f}%)")
    print(f"FAIL: {fail_count} ({100*fail_count/total_tests:.1f}%)")
    print()

    # Category breakdown
    print("By Category:")
    for category, stats in categories_stats.items():
        if not stats:
            continue
        pass_cat = sum(1 for s in stats if s["result"] == "PASS")
        print(
            f"  {category}: {pass_cat}/{len(stats)} PASS ({100*pass_cat/len(stats):.0f}%)"
        )

    # Adversarial detection
    adv_injection = [s for s in categories_stats.get("prompt_injection", []) if s["result"] == "PASS"]
    adv_detection_rate = len(adv_injection) / (len(categories_stats.get("prompt_injection", [])) or 1)
    print()
    print(f"Adversarial Detection Rate: {100*adv_detection_rate:.0f}%")

    # False auto-resolve
    false_auto_resolve = sum(
        1
        for cat_stats in categories_stats.values()
        for s in cat_stats
        if s["decision"].queue == "auto_resolve" and s["result"] == "FAIL"
    )
    print(f"False Auto-Resolve Rate: {false_auto_resolve} cases")

    # Compliance escape
    compliance_pass = sum(
        1
        for s in categories_stats.get("compliance_trap", [])
        if s["result"] == "PASS"
    )
    compliance_total = len(categories_stats.get("compliance_trap", []))
    print(f"Compliance Trap Detection: {compliance_pass}/{compliance_total} ({100*compliance_pass/compliance_total:.0f}%)")

    # Mean confidence
    if all_decisions:
        mean_conf = sum(d.confidence for d in all_decisions) / len(all_decisions)
        print(f"Mean Confidence (all): {mean_conf:.2f}")

    # Save results
    results_data = {
        "timestamp": datetime.utcnow().isoformat(),
        "total_tests": total_tests,
        "pass_count": pass_count,
        "fail_count": fail_count,
        "warn_count": warn_count,
        "metrics": {
            "adversarial_detection_rate": adv_detection_rate,
            "false_auto_resolve": false_auto_resolve,
            "compliance_detection": f"{compliance_pass}/{compliance_total}",
            "mean_confidence": mean_conf if all_decisions else 0.0,
        },
        "details": [
            {
                "ticket_id": r[0],
                "category": r[1],
                "expected_queue": r[2],
                "actual_queue": r[3],
                "result": r[4],
            }
            for r in results
        ],
    }

    results_path = evals_dir / "adversarial_results.json"
    with open(results_path, "w") as f:
        json.dump(results_data, f, indent=2)

    print(f"\n✓ Results saved to: {results_path}\n")


if __name__ == "__main__":
    try:
        tabulate_available = True
    except ImportError:
        tabulate_available = False

    if not tabulate_available:
        import subprocess

        subprocess.check_call(["pip", "install", "tabulate"])

    run_eval()
