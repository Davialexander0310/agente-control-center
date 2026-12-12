from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from app.database import Base

class Agent(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False)
    status = Column(String, default="online")
    last_seen = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    last_heartbeat = Column(DateTime, nullable=True)
    capabilities = Column(JSON, nullable=False, default=list)

class Event(Base):
    __tablename__ = "events"

    event_id = Column(String, primary_key=True, index=True)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False, index=True)
    agent_name = Column(String, nullable=False)
    event_type = Column(String, nullable=False, index=True)
    severity = Column(String, default="info")
    title = Column(String, nullable=False)
    payload = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    session_id = Column(String, nullable=True, index=True)

class Approval(Base):
    __tablename__ = "approvals"

    id = Column(String, primary_key=True, index=True)
    event_id = Column(String, ForeignKey("events.event_id"), nullable=False)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    agent_name = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    payload = Column(JSON, default=dict)
    status = Column(String, default="pending", index=True)  # pending | approved | rejected
    decided_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Task(Base):
    __tablename__ = "tasks"

    id = Column(String, primary_key=True, index=True)
    action = Column(String, nullable=False)
    title = Column(String, nullable=False)
    status = Column(String, default="pending_approval", index=True)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False, index=True)
    requested_by = Column(String, nullable=False, default="ACC")
    output = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    approved_at = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)



class AgentSession(Base):
    __tablename__ = "agent_sessions"
    __table_args__ = (
        UniqueConstraint(
            "provider",
            "external_session_id",
            name="uq_agent_session_provider_external_id",
        ),
    )

    id = Column(String, primary_key=True, index=True)
    provider = Column(String(40), nullable=False, index=True)
    external_session_id = Column(String(255), nullable=False)
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False, index=True)
    agent_name = Column(String(200), nullable=False)
    display_name = Column(String(160), nullable=True)
    project_name = Column(String(160), nullable=True)
    model = Column(String(120), nullable=True)
    status = Column(String(20), nullable=False, default="unknown", index=True)
    started_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    last_activity_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc), index=True)
    ended_at = Column(DateTime, nullable=True)
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    reasoning_tokens = Column(Integer, nullable=True)
    cache_read_tokens = Column(Integer, nullable=True)
    cache_write_tokens = Column(Integer, nullable=True)
