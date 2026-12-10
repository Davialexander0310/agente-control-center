from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4
from pydantic import BaseModel, Field

EventType = Literal[
    "task.started",
    "task.completed",
    "approval.required",
    "error.raised",
    "agent.heartbeat",
    "session.started",
    "session.ended",
    "tool.completed",
    "tool.failed",
]

SeverityType = Literal["info", "warning", "high", "critical"]

class EventCreate(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid4()))
    agent_id: str = Field(..., min_length=1, examples=["n8n-finance-bot"])
    agent_name: str = Field(..., min_length=1, examples=["Agente Financeiro"])
    session_id: str | None = Field(default=None, min_length=1, max_length=128)
    event_type: EventType
    severity: SeverityType = "info"
    title: str = Field(..., min_length=1, examples=["Aprovar pagamento de fornecedor"])
    description: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ApprovalDecision(BaseModel):
    decision: Literal["approved", "rejected"]


class SessionLogin(BaseModel):
    api_key: str = Field(..., min_length=16, max_length=256)


class AgentHeartbeat(BaseModel):
    agent_id: str = Field(..., min_length=1, max_length=128)
    agent_name: str = Field(..., min_length=1, max_length=200)
    capabilities: list[str] | None = Field(default=None, max_length=40)
