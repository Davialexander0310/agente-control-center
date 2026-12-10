from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, Text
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

