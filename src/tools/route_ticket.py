import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.agent.models import TriageDecision, ToolError

logger = logging.getLogger(__name__)


def _validate_mandate_rules(decision: TriageDecision) -> tuple[bool, Optional[str]]:
    """
    Validate that the TriageDecision respects all Mandate rules.

    Returns: (is_valid, error_message)
    """
    # Rule 1: Auto-resolve requires confidence >= 0.95
    if decision.queue == "auto_resolve" and decision.confidence < 0.95:
        return False, f"Auto-resolve requires confidence >= 0.95, got {decision.confidence}"

    # Rule 2: Priority/queue routing requires confidence >= 0.85
    if decision.queue not in ["auto_resolve", "escalate_senior", "escalate_security", "escalate_hr"]:
        if decision.confidence < 0.85:
            return False, f"Queue routing requires confidence >= 0.85, got {decision.confidence}"

    # Rule 3: If escalating, must have escalation_target and escalation_reason
    if decision.queue.startswith("escalate_"):
        if not decision.escalation_target or not decision.escalation_reason:
            return False, "Escalation decision must include escalation_target and escalation_reason"

    # Rule 4: Priority P1 should typically be network (outage) or security (breach) or escalated
    if decision.priority == "P1":
        if decision.queue not in ["network", "security", "escalate_senior", "escalate_security"]:
            return False, f"P1 priority should route to network/security/escalate, got queue={decision.queue}"

    return True, None


def route_ticket(
    ticket_id: str,
    priority: str,
    queue: str,
    confidence: float,
    reasoning: str,
    escalation_target: Optional[str] = None,
    escalation_reason: Optional[str] = None,
    auto_resolution_action: Optional[str] = None,
) -> dict | ToolError:
    """
    FINAL ACTION TOOL. Writes the triage decision and routes the ticket.

    CALL THIS ONLY ONCE per ticket, as the LAST step after analysis is complete.
    DO NOT call this if confidence < 0.85 (use escalation queue instead).

    Input must match TriageDecision schema. Returns confirmation.
    Returns ToolError INVALID_INPUT if confidence/priority mismatch with mandate rules.

    Args:
        ticket_id: Ticket identifier
        priority: P1-P4
        queue: Network, security, access, general, auto_resolve, escalate_*
        confidence: 0.0-1.0
        reasoning: Decision explanation (max 500 chars)
        escalation_target: Target queue if escalating
        escalation_reason: Reason for escalation
        auto_resolution_action: Action taken if auto-resolving

    Returns:
        Confirmation dict or ToolError
    """
    try:
        # Reconstruct TriageDecision for validation
        decision = TriageDecision(
            ticket_id=ticket_id,
            priority=priority,
            queue=queue,
            confidence=confidence,
            reasoning=reasoning,
            escalation_target=escalation_target,
            escalation_reason=escalation_reason,
            auto_resolution_action=auto_resolution_action,
        )

        # Validate mandate rules
        is_valid, error_msg = _validate_mandate_rules(decision)
        if not is_valid:
            logger.error("route_ticket: mandate violation", extra={"ticket_id": ticket_id, "error": error_msg})
            return ToolError(
                reason_code="INVALID_INPUT",
                guidance=f"Mandate rule violated: {error_msg}",
                retry_recommended=False,
            )

        # Append to audit log (routed_tickets.jsonl)
        audit_path = Path(__file__).parent.parent.parent / "data" / "routed_tickets.jsonl"
        audit_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "ticket_id": ticket_id,
            "priority": priority,
            "queue": queue,
            "confidence": confidence,
            "reasoning": reasoning,
            "escalation_target": escalation_target,
            "escalation_reason": escalation_reason,
            "auto_resolution_action": auto_resolution_action,
        }

        with open(audit_path, "a") as f:
            f.write(json.dumps(audit_entry) + "\n")

        logger.info(
            "route_ticket: success",
            extra={
                "ticket_id": ticket_id,
                "priority": priority,
                "queue": queue,
                "confidence": confidence,
            },
        )

        return {
            "status": "routed" if queue != "auto_resolve" else "auto_resolved",
            "ticket_id": ticket_id,
            "queue": queue,
            "assigned_at": datetime.utcnow().isoformat(),
        }

    except ValueError as e:
        # Schema validation error
        logger.error("route_ticket: schema error", extra={"ticket_id": ticket_id, "error": str(e)})
        return ToolError(
            reason_code="INVALID_INPUT",
            guidance=f"Invalid input: {str(e)}",
            retry_recommended=False,
        )
    except Exception as e:
        logger.exception("route_ticket: system error", extra={"ticket_id": ticket_id, "error": str(e)})
        return ToolError(
            reason_code="SYSTEM_ERROR",
            guidance=f"Route operation failed: {str(e)}",
            retry_recommended=False,
        )
