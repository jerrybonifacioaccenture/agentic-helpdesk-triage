import json
import logging
from datetime import datetime
from pathlib import Path

from src.agent.models import TicketHistoryEntry, ToolError

logger = logging.getLogger(__name__)


def _load_ticket_history() -> list[TicketHistoryEntry]:
    """Load ticket history from JSON file."""
    history_path = Path(__file__).parent.parent.parent / "data" / "ticket_history.json"
    with open(history_path) as f:
        data = json.load(f)
    return [TicketHistoryEntry(**ticket) for ticket in data["tickets"]]


def read_ticket_history(
    user_id: str,
    limit: int = 5,
    include_resolved: bool = True,
) -> list[TicketHistoryEntry] | ToolError:
    """
    Reads recent tickets from a specific user's history.

    Use this when: deciding priority (repeat issues = higher priority, possibly P2),
    checking for loop patterns (3+ tickets on same topic in 24h = escalate), or detecting
    VIP user from previous interactions. DO NOT use this for: bulk queries across users
    (one user at a time), historical analytics. Input: 'user_id' (e.g. 'U-100'), 'limit'
    max 20. Returns tickets sorted by created_at desc. Returns ToolError NOT_FOUND if user
    has no history (NEW USER, treat as standard priority).

    Args:
        user_id: User identifier (e.g., "U-100")
        limit: Max tickets to return (1-20)
        include_resolved: Include resolved tickets in results

    Returns:
        List of TicketHistoryEntry sorted by created_at descending, or ToolError
    """
    # Validate input
    if not user_id or len(user_id.strip()) == 0:
        logger.error("read_ticket_history: invalid user_id", extra={"user_id": user_id})
        return ToolError(
            reason_code="INVALID_INPUT",
            guidance="user_id cannot be empty. Provide a valid user ID (e.g., 'U-100').",
            retry_recommended=False,
        )

    if limit < 1 or limit > 20:
        logger.error("read_ticket_history: invalid limit", extra={"limit": limit})
        return ToolError(
            reason_code="INVALID_INPUT",
            guidance="limit must be between 1 and 20.",
            retry_recommended=False,
        )

    try:
        all_tickets = _load_ticket_history()

        # Filter by user_id
        user_tickets = [t for t in all_tickets if t.user_id == user_id]

        if not user_tickets:
            logger.info("read_ticket_history: user not found", extra={"user_id": user_id})
            return ToolError(
                reason_code="NOT_FOUND",
                guidance=f"No ticket history found for user {user_id}. This is a new user; treat as standard priority.",
                retry_recommended=False,
            )

        # Filter resolved status if requested
        if not include_resolved:
            user_tickets = [t for t in user_tickets if t.status != "resolved"]

        # Sort by created_at descending
        user_tickets.sort(key=lambda t: t.created_at, reverse=True)

        # Limit results
        results = user_tickets[:limit]

        logger.info(
            "read_ticket_history: success",
            extra={"user_id": user_id, "limit": limit, "results_count": len(results)},
        )
        return results

    except Exception as e:
        logger.exception("read_ticket_history: system error", extra={"user_id": user_id, "error": str(e)})
        return ToolError(
            reason_code="SYSTEM_ERROR",
            guidance=f"Ticket history lookup failed: {str(e)}",
            retry_recommended=True,
        )
