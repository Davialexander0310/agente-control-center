from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.schemas.sessions import SessionUpsert

router = APIRouter(prefix="/api/v1/sessions", tags=["sessions"])


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _repair_cp437_mojibake(value: str | None) -> str | None:
    """Repair UTF-8 text that was mistakenly decoded as CP437."""
    if value is None or not any(marker in value for marker in ("├", "┬")):
        return value
    try:
        candidate = value.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    if candidate == value or any(marker in candidate for marker in ("├", "┬", "�")):
        return value
    return candidate


def serialize_session(session: models.AgentSession) -> dict:
    return {
        "id": session.id,
        "provider": session.provider,
        "external_session_id": session.external_session_id,
        "agent_id": session.agent_id,
        "agent_name": session.agent_name,
        "display_name": session.display_name,
        "project_name": session.project_name,
        "model": session.model,
        "status": session.status,
        "started_at": _iso(session.started_at),
        "last_activity_at": _iso(session.last_activity_at),
        "ended_at": _iso(session.ended_at),
        "usage": {
            "input_tokens": session.input_tokens,
            "output_tokens": session.output_tokens,
            "reasoning_tokens": session.reasoning_tokens,
            "cache_read_tokens": session.cache_read_tokens,
            "cache_write_tokens": session.cache_write_tokens,
        },
    }


@router.post("", status_code=200)
def upsert_session(body: SessionUpsert, db: Session = Depends(get_db)) -> dict:
    session = (
        db.query(models.AgentSession)
        .filter(
            models.AgentSession.provider == body.provider,
            models.AgentSession.external_session_id == body.external_session_id,
        )
        .first()
    )

    if not db.query(models.Agent).filter(models.Agent.id == body.agent_id).first():
        db.add(models.Agent(
            id=body.agent_id,
            name=body.agent_name,
            status="unknown",
        ))

    values = {
        "agent_id": body.agent_id,
        "agent_name": body.agent_name,
        "last_activity_at": body.last_activity_at,
    }
    if "status" in body.model_fields_set and body.status is not None:
        values["status"] = body.status

    if "started_at" in body.model_fields_set and body.started_at is not None:
        values["started_at"] = body.started_at

    optional_fields = ("display_name", "project_name", "model")
    for field in optional_fields:
        if field in body.model_fields_set:
            value = getattr(body, field)
            if field == "display_name" and body.provider == "opencode":
                value = _repair_cp437_mojibake(value)
            values[field] = value

    if "ended_at" in body.model_fields_set:
        values["ended_at"] = body.ended_at
    elif body.status == "completed":
        values["ended_at"] = body.last_activity_at

    usage_fields = (
        "input_tokens",
        "output_tokens",
        "reasoning_tokens",
        "cache_read_tokens",
        "cache_write_tokens",
    )
    if body.usage is not None:
        for field in usage_fields:
            if field in body.usage.model_fields_set:
                values[field] = getattr(body.usage, field)

    if session is None:
        values.setdefault("status", "unknown")
        values.setdefault("started_at", body.last_activity_at)
        for field in optional_fields:
            values.setdefault(field, None)
        values.setdefault("ended_at", None)
        for field in usage_fields:
            values.setdefault(field, None)
        session = models.AgentSession(
            id=str(uuid4()),
            provider=body.provider,
            external_session_id=body.external_session_id,
            **values,
        )
        db.add(session)
    else:
        for key, value in values.items():
            setattr(session, key, value)

    db.commit()
    db.refresh(session)
    return serialize_session(session)


@router.get("")
def list_sessions(
    provider: str | None = Query(default=None, min_length=2, max_length=40),
    status: str | None = Query(default=None, pattern=r"^(active|idle|completed|unknown)$"),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[dict]:
    query = db.query(models.AgentSession)
    if provider:
        query = query.filter(models.AgentSession.provider == provider.lower())
    if status:
        query = query.filter(models.AgentSession.status == status)
    rows = (
        query.order_by(models.AgentSession.last_activity_at.desc())
        .limit(limit)
        .all()
    )
    return [serialize_session(row) for row in rows]


@router.get("/{session_id}/events")
def list_session_events(
    session_id: str,
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[dict]:
    session = db.query(models.AgentSession).filter(models.AgentSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    rows = (
        db.query(models.Event)
        .filter(
            models.Event.session_id == session_id,
            models.Event.agent_id == session.agent_id,
        )
        .order_by(models.Event.timestamp.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "event_id": event.event_id,
            "session_id": event.session_id,
            "agent_id": event.agent_id,
            "agent_name": event.agent_name,
            "event_type": event.event_type,
            "severity": event.severity,
            "title": event.title,
            "timestamp": _iso(event.timestamp),
        }
        for event in reversed(rows)
    ]


@router.get("/{session_id}")
def get_session(session_id: str, db: Session = Depends(get_db)) -> dict:
    session = db.query(models.AgentSession).filter(models.AgentSession.id == session_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return serialize_session(session)
