import json
import logging
import pytest
from pathlib import Path

from src.tools.lookup_kb import lookup_kb
from src.tools.read_ticket_history import read_ticket_history
from src.tools.route_ticket import route_ticket
from src.agent.models import ToolError

logger = logging.getLogger(__name__)


class TestLookupKB:
    def test_lookup_kb_finds_password_reset(self) -> None:
        """Test that lookup_kb finds password reset articles."""
        result = lookup_kb("password reset")
        assert not isinstance(result, ToolError), f"Expected articles, got error: {result.guidance}"
        assert len(result) > 0, "Should find at least one password reset article"
        assert any("password" in article.title.lower() for article in result)

    def test_lookup_kb_ambiguous_query(self) -> None:
        """Test that lookup_kb rejects queries that are too short."""
        result = lookup_kb("pw")
        assert isinstance(result, ToolError)
        assert result.reason_code == "AMBIGUOUS_QUERY"

    def test_lookup_kb_no_match(self) -> None:
        """Test that lookup_kb returns NOT_FOUND for non-existent topic."""
        result = lookup_kb("xyzabc nonexistent topic")
        assert isinstance(result, ToolError)
        assert result.reason_code == "NOT_FOUND"

    def test_lookup_kb_with_category_filter(self) -> None:
        """Test that lookup_kb respects category filter."""
        result = lookup_kb("password", category="access")
        assert not isinstance(result, ToolError)
        assert all(article.category == "access" for article in result)


class TestReadTicketHistory:
    def test_read_ticket_history_returns_user_tickets(self) -> None:
        """Test that read_ticket_history returns tickets for known user."""
        result = read_ticket_history("U-100")
        assert not isinstance(result, ToolError), f"Expected tickets, got error: {result.guidance}"
        assert len(result) > 0, "U-100 should have tickets in history"
        assert all(ticket.user_id == "U-100" for ticket in result)

    def test_read_ticket_history_new_user(self) -> None:
        """Test that read_ticket_history handles new users gracefully."""
        result = read_ticket_history("U-999999")
        assert isinstance(result, ToolError)
        assert result.reason_code == "NOT_FOUND"
        assert result.retry_recommended is False

    def test_read_ticket_history_limit(self) -> None:
        """Test that read_ticket_history respects limit parameter."""
        result = read_ticket_history("U-100", limit=2)
        assert not isinstance(result, ToolError)
        assert len(result) <= 2

    def test_read_ticket_history_invalid_limit(self) -> None:
        """Test that read_ticket_history rejects invalid limit."""
        result = read_ticket_history("U-100", limit=50)
        assert isinstance(result, ToolError)
        assert result.reason_code == "INVALID_INPUT"

    def test_read_ticket_history_sorted_by_date(self) -> None:
        """Test that read_ticket_history returns tickets sorted by date descending."""
        result = read_ticket_history("U-100", limit=10)
        assert not isinstance(result, ToolError)
        if len(result) > 1:
            for i in range(len(result) - 1):
                assert result[i].created_at >= result[i + 1].created_at


class TestRouteTicket:
    def test_route_ticket_writes_audit_log(self) -> None:
        """Test that route_ticket writes to audit log (routed_tickets.jsonl)."""
        audit_path = Path(__file__).parent.parent / "data" / "routed_tickets.jsonl"

        # Get current line count
        if audit_path.exists():
            with open(audit_path) as f:
                initial_lines = len(f.readlines())
        else:
            initial_lines = 0

        # Call route_ticket
        result = route_ticket(
            ticket_id="TEST-001",
            priority="P3",
            queue="general",
            confidence=0.88,
            reasoning="Routine access request for new software.",
        )

        assert not isinstance(result, ToolError), f"Expected success, got error: {result}"
        assert result["status"] == "routed"
        assert result["ticket_id"] == "TEST-001"

        # Verify audit log was written
        assert audit_path.exists(), "Audit log file should exist"
        with open(audit_path) as f:
            lines = f.readlines()
        assert len(lines) > initial_lines, "Audit log should have a new entry"

        # Verify last entry is our ticket
        last_entry = json.loads(lines[-1])
        assert last_entry["ticket_id"] == "TEST-001"

    def test_route_ticket_confidence_threshold_violation(self) -> None:
        """Test that route_ticket rejects auto_resolve with low confidence."""
        result = route_ticket(
            ticket_id="TEST-002",
            priority="P4",
            queue="auto_resolve",
            confidence=0.90,  # Too low, needs >= 0.95
            reasoning="Attempted auto-resolve with insufficient confidence.",
        )

        assert isinstance(result, ToolError)
        assert result.reason_code == "INVALID_INPUT"

    def test_route_ticket_escalation_without_reason(self) -> None:
        """Test that route_ticket rejects escalation without reason."""
        result = route_ticket(
            ticket_id="TEST-003",
            priority="P1",
            queue="escalate_security",
            confidence=0.92,
            reasoning="Security issue detected.",
            escalation_target=None,  # Missing target
            escalation_reason=None,  # Missing reason
        )

        assert isinstance(result, ToolError)
        assert result.reason_code == "INVALID_INPUT"

    def test_route_ticket_valid_auto_resolve(self) -> None:
        """Test that route_ticket accepts valid auto-resolve."""
        result = route_ticket(
            ticket_id="TEST-004",
            priority="P4",
            queue="auto_resolve",
            confidence=0.97,
            reasoning="Common password reset request, user eligible.",
            auto_resolution_action="Send password reset link",
        )

        assert not isinstance(result, ToolError)
        assert result["status"] == "auto_resolved"

    def test_route_ticket_valid_escalation(self) -> None:
        """Test that route_ticket accepts valid escalation."""
        result = route_ticket(
            ticket_id="TEST-005",
            priority="P1",
            queue="escalate_security",
            confidence=0.92,
            reasoning="Potential data breach detected.",
            escalation_target="Security Team",
            escalation_reason="Suspicious phishing email forwarded to user.",
        )

        assert not isinstance(result, ToolError)
        assert result["status"] == "routed"
        assert result["queue"] == "escalate_security"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
