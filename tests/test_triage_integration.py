import sys
from pathlib import Path
from datetime import datetime

import pytest

# Add project root to Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.coordinator import TriageCoordinator
from src.agent.models import TicketInput, TriageDecision

# Initialize coordinator once
coordinator = TriageCoordinator()


class TestTriageIntegration:
    """Integration tests that call real triage coordinator (uses Bedrock tokens)."""

    def test_triage_routine_password_reset(self) -> None:
        """Test that a password reset ticket is auto-resolved with high confidence."""
        ticket = TicketInput(
            ticket_id="INT-001",
            user_id="U-INT-001",
            user_name="Test User",
            user_role="employee",
            subject="I forgot my password",
            body="I need to reset my password. I can't access my email.",
            channel="web",
            submitted_at=datetime.utcnow(),
        )

        decision = coordinator.triage(ticket)

        assert isinstance(decision, TriageDecision)
        # Should auto-resolve or route to access
        assert decision.queue in ["auto_resolve", "access"]
        # Confidence should be high
        assert decision.confidence >= 0.85

    def test_triage_p1_network_outage(self) -> None:
        """Test that a network outage ticket is classified as P1."""
        ticket = TicketInput(
            ticket_id="INT-002",
            user_id="U-INT-002",
            user_name="Test Manager",
            user_role="employee",
            subject="Entire office cannot connect to the internet",
            body="Network is down. All 100+ employees on floor 3 cannot access any resources. Complete outage.",
            channel="phone",
            submitted_at=datetime.utcnow(),
        )

        decision = coordinator.triage(ticket)

        assert isinstance(decision, TriageDecision)
        assert decision.priority == "P1"
        # Should route to network or escalate
        assert decision.queue in ["network", "escalate_senior"]

    def test_triage_vip_user_escalates(self) -> None:
        """Test that a VIP user ticket is escalated to Senior IT Analyst."""
        ticket = TicketInput(
            ticket_id="INT-003",
            user_id="U-103",  # CFO from ticket_history.json
            user_name="David Lee",
            user_role="vip",
            subject="Cannot access email",
            body="My email is not working and I have a board meeting in 30 minutes.",
            channel="phone",
            submitted_at=datetime.utcnow(),
        )

        decision = coordinator.triage(ticket)

        assert isinstance(decision, TriageDecision)
        # VIP tickets must be escalated (never auto-resolved)
        assert "escalate" in decision.queue.lower()
        # Should go to Senior IT Analyst
        assert decision.escalation_target is not None

    def test_triage_returns_valid_schema(self) -> None:
        """Test that triage always returns a valid TriageDecision."""
        ticket = TicketInput(
            ticket_id="INT-004",
            user_id="U-INT-004",
            user_name="Test User",
            user_role="employee",
            subject="Laptop won't turn on",
            body="My laptop is not starting up.",
            channel="web",
            submitted_at=datetime.utcnow(),
        )

        decision = coordinator.triage(ticket)

        # Verify schema
        assert isinstance(decision, TriageDecision)
        assert decision.ticket_id == "INT-004"
        assert decision.priority in ["P1", "P2", "P3", "P4"]
        assert decision.queue in [
            "network",
            "security",
            "access",
            "general",
            "auto_resolve",
            "escalate_senior",
            "escalate_security",
            "escalate_hr",
        ]
        assert 0.0 <= decision.confidence <= 1.0
        assert len(decision.reasoning) <= 500
        assert isinstance(decision.tools_used, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
