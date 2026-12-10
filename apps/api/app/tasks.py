from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models
from app.action_catalog import get_action_definition, list_available_actions
from app.database import get_db
from app.schemas.tasks import TaskCreate, TaskResult
from app.ws import manager

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])
EXECUTOR_AGENT_ID = "pc-executor-01"


def serialize_task(task: models.Task) -> dict:
    return {
        "id": task.id,
        "action": task.action,
        "title": task.title,
        "status": task.status,
        "agent_id": task.agent_id,
        "requested_by": task.requested_by,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "approved_at": task.approved_at.isoformat() if task.approved_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "finished_at": task.finished_at.isoformat() if task.finished_at else None,
        "output": task.output,
        "error": task.error,
    }


@router.get("/actions")
def get_actions() -> list[dict]:
    """List the actions currently enabled in the Executor catalog."""
    return list_available_actions()


@router.post("", status_code=201)
async def create_task(body: TaskCreate, db: Session = Depends(get_db)) -> dict:
    action = get_action_definition(body.action)
    if not action or action.get("enabled") is not True:
        raise HTTPException(status_code=422, detail="Ação não cadastrada ou indisponível.")

    if action.get("requires_approval") is not True:
        raise HTTPException(status_code=409, detail="Ação sem aprovação humana não está habilitada.")

    executor = db.query(models.Agent).filter(models.Agent.id == EXECUTOR_AGENT_ID).first()
    if not executor:
        db.add(models.Agent(
            id=EXECUTOR_AGENT_ID,
            name="ACC Windows Executor",
            status="online",
            last_heartbeat=None,
        ))

    task = models.Task(
        id=str(uuid4()),
        action=body.action,
        title=action["title"],
        status="pending_approval",
        agent_id=EXECUTOR_AGENT_ID,
        requested_by=body.requested_by,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "task.awaiting_approval",
        "task_id": task.id,
        "title": task.title,
    })
    return serialize_task(task)


@router.get("")
def list_tasks(status: str = "all", db: Session = Depends(get_db)) -> list[dict]:
    query = db.query(models.Task)
    if status != "all":
        query = query.filter(models.Task.status == status)
    tasks = query.order_by(models.Task.created_at.desc()).limit(100).all()
    return [serialize_task(task) for task in tasks]


@router.post("/{task_id}/approve")
async def approve_task(task_id: str, db: Session = Depends(get_db)) -> dict:
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Task is not awaiting approval")
    task.status = "queued"
    task.approved_at = datetime.now(timezone.utc)
    db.commit()
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "task.approved",
        "task_id": task.id,
    })
    return serialize_task(task)


@router.post("/{task_id}/reject")
async def reject_task(task_id: str, db: Session = Depends(get_db)) -> dict:
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Task is not awaiting approval")
    task.status = "rejected"
    task.finished_at = datetime.now(timezone.utc)
    db.commit()
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "task.rejected",
        "task_id": task.id,
    })
    return serialize_task(task)


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, db: Session = Depends(get_db)) -> dict:
    """Cancel a task before the Executor claims it; running tasks cannot be interrupted."""
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status not in ("pending_approval", "queued"):
        raise HTTPException(
            status_code=409,
            detail="A tarefa só pode ser cancelada antes de começar a execução.",
        )
    task.status = "cancelled"
    task.finished_at = datetime.now(timezone.utc)
    db.commit()
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "task.cancelled",
        "task_id": task.id,
    })
    return serialize_task(task)


@router.get("/next/{agent_id}")
async def claim_next_task(agent_id: str, db: Session = Depends(get_db)) -> dict:
    if agent_id != EXECUTOR_AGENT_ID:
        raise HTTPException(status_code=403, detail="Agent is not allowed to claim PC tasks")
    task = (
        db.query(models.Task)
        .filter(models.Task.agent_id == agent_id, models.Task.status == "queued")
        .order_by(models.Task.created_at.asc())
        .first()
    )
    if not task:
        return {"task": None}
    started_at = datetime.now(timezone.utc)
    claimed = (
        db.query(models.Task)
        .filter(models.Task.id == task.id, models.Task.status == "queued")
        .update(
            {"status": "running", "started_at": started_at},
            synchronize_session=False,
        )
    )
    db.commit()
    if not claimed:
        return {"task": None}
    db.refresh(task)
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "task.started",
        "task_id": task.id,
    })
    return {"task": serialize_task(task)}


@router.post("/{task_id}/result")
async def submit_task_result(
    task_id: str, body: TaskResult, db: Session = Depends(get_db)
) -> dict:
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if body.agent_id != task.agent_id or body.agent_id != EXECUTOR_AGENT_ID:
        raise HTTPException(status_code=403, detail="Agent does not own this task")
    if task.status != "running":
        raise HTTPException(status_code=409, detail="Task is not running")
    now = body.finished_at
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    task.status = body.status
    task.output = body.output
    task.error = body.error
    task.finished_at = now
    db.add(models.Event(
        event_id=str(uuid4()),
        agent_id=body.agent_id,
        agent_name="ACC Windows Executor",
        event_type="task.completed" if body.status == "completed" else "error.raised",
        severity="info" if body.status == "completed" else "warning",
        title=f"{task.title}: {body.status}",
        payload={"task_id": task.id, "output": body.output, "error": body.error},
        timestamp=now,
    ))
    db.commit()
    await manager.broadcast({
        "type": "state_updated",
        "event_type": f"task.{body.status}",
        "task_id": task.id,
    })
    return serialize_task(task)
