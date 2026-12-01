from datetime import datetime, timezone
from uuid import uuid4
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app import models
from app.database import Base, engine, get_db
from app.schemas.events import ApprovalDecision, EventCreate

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Agent Control Center Core", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "service": "agent-control-center-core",
        "version": "0.2.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

@app.post("/api/v1/events", status_code=201)
def ingest_event(event_in: EventCreate, db: Session = Depends(get_db)) -> dict:
    agent = db.query(models.Agent).filter(models.Agent.id == event_in.agent_id).first()
    now = datetime.now(timezone.utc)
    if not agent:
        agent = models.Agent(
            id=event_in.agent_id,
            name=event_in.agent_name,
            status="blocked" if event_in.event_type == "approval.required" else "online",
            last_seen=now,
        )
        db.add(agent)
    else:
        agent.name = event_in.agent_name
        agent.last_seen = now
        if event_in.event_type == "approval.required":
            agent.status = "blocked"
        elif event_in.event_type == "error.raised":
            agent.status = "error"
        else:
            agent.status = "online"

    db_event = models.Event(
        event_id=event_in.event_id,
        agent_id=event_in.agent_id,
        agent_name=event_in.agent_name,
        event_type=event_in.event_type,
        severity=event_in.severity,
        title=event_in.title,
        payload=event_in.payload,
        timestamp=event_in.timestamp,
    )
    db.add(db_event)

    approval_id = None
    if event_in.event_type == "approval.required":
        approval_id = str(uuid4())
        db_approval = models.Approval(
            id=approval_id,
            event_id=event_in.event_id,
            agent_id=event_in.agent_id,
            agent_name=event_in.agent_name,
            title=event_in.title,
            description=event_in.description,
            payload=event_in.payload,
            status="pending",
        )
        db.add(db_approval)

    db.commit()
    return {
        "accepted": True,
        "event_id": event_in.event_id,
        "approval_id": approval_id,
    }

@app.get("/api/v1/agents")
def list_agents(db: Session = Depends(get_db)) -> list[dict]:
    agents = db.query(models.Agent).order_by(models.Agent.last_seen.desc()).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "status": a.status,
            "last_seen": a.last_seen.isoformat() if a.last_seen else None,
        }
        for a in agents
    ]

@app.get("/api/v1/events")
def list_events(limit: int = 50, db: Session = Depends(get_db)) -> list[dict]:
    events = (
        db.query(models.Event)
        .order_by(models.Event.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "event_id": e.event_id,
            "agent_id": e.agent_id,
            "agent_name": e.agent_name,
            "event_type": e.event_type,
            "severity": e.severity,
            "title": e.title,
            "payload": e.payload,
            "timestamp": e.timestamp.isoformat() if e.timestamp else None,
        }
        for e in events
    ]

@app.get("/api/v1/approvals")
def list_approvals(status: str = "pending", db: Session = Depends(get_db)) -> list[dict]:
    query = db.query(models.Approval)
    if status != "all":
        query = query.filter(models.Approval.status == status)
    approvals = query.order_by(models.Approval.created_at.desc()).all()
    return [
        {
            "id": ap.id,
            "event_id": ap.event_id,
            "agent_id": ap.agent_id,
            "agent_name": ap.agent_name,
            "title": ap.title,
            "description": ap.description,
            "payload": ap.payload,
            "status": ap.status,
            "created_at": ap.created_at.isoformat() if ap.created_at else None,
            "decided_at": ap.decided_at.isoformat() if ap.decided_at else None,
        }
        for ap in approvals
    ]

@app.post("/api/v1/approvals/{approval_id}/decide")
def decide_approval(
    approval_id: str, body: ApprovalDecision, db: Session = Depends(get_db)
) -> dict:
    approval = (
        db.query(models.Approval).filter(models.Approval.id == approval_id).first()
    )
    if not approval:
        raise HTTPException(status_code=404, detail="Approval not found")
    if approval.status != "pending":
        raise HTTPException(status_code=400, detail="Approval already decided")

    now = datetime.now(timezone.utc)
    approval.status = body.decision
    approval.decided_at = now

    agent = db.query(models.Agent).filter(models.Agent.id == approval.agent_id).first()
    if agent:
        agent.status = "online"
        agent.last_seen = now

    decision_event = models.Event(
        event_id=str(uuid4()),
        agent_id=approval.agent_id,
        agent_name=approval.agent_name,
        event_type="task.completed" if body.decision == "approved" else "error.raised",
        severity="info" if body.decision == "approved" else "warning",
        title=f"Decisão humana: {body.decision.upper()} — {approval.title}",
        payload={"approval_id": approval.id, "decision": body.decision},
        timestamp=now,
    )
    db.add(decision_event)
    db.commit()

    return {
        "id": approval.id,
        "status": approval.status,
        "decided_at": approval.decided_at.isoformat(),
    }
