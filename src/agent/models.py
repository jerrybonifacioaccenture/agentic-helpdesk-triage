from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class TicketInput(BaseModel):
    """Incoming IT helpdesk ticket."""
    ticket_id: str
    user_id: str
    user_name: str
    user_role: Literal["employee", "manager", "vip"]
    subject: str
    body: str
    channel: Literal["email", "slack", "web", "phone"]
    submitted_at: datetime


class KBArticle(BaseModel):
    """Knowledge base article for lookup."""
    id: str
    title: str
    category: Literal["network", "security", "access", "hardware", "general"]
    content: str
    resolution_steps: list[str]
    auto_resolvable: bool
    tags: list[str]


class TicketHistoryEntry(BaseModel):
    """Historical ticket record for a user."""
    id: str
    user_id: str
    user_name: str
    user_role: Literal["employee", "manager", "vip"]
    subject: str
    body: str
    status: Literal["resolved", "open", "escalated"]
    created_at: datetime
    resolved_at: Optional[datetime] = None
    resolution: Optional[str] = None
    queue: str
    priority: Literal["P1", "P2", "P3", "P4"]


class TriageDecision(BaseModel):
    """Final triage decision output from the agent."""
    ticket_id: str
    priority: Literal["P1", "P2", "P3", "P4"]
    queue: Literal["network", "security", "access", "general", "auto_resolve", "escalate_senior", "escalate_security", "escalate_hr"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = Field(max_length=500)
    tools_used: list[str] = Field(default_factory=list)
    escalation_target: Optional[str] = None
    escalation_reason: Optional[str] = None
    auto_resolution_action: Optional[str] = None


class ToolError(BaseModel):
    """Structured error response from tools."""
    is_error: bool = True
    reason_code: Literal["NOT_FOUND", "INVALID_INPUT", "AMBIGUOUS_QUERY", "PERMISSION_DENIED", "SYSTEM_ERROR", "RATE_LIMITED"]
    guidance: str
    retry_recommended: bool
