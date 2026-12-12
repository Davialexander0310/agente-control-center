import os
import secrets
import time
from urllib.parse import urlsplit
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app import integrations, models, sessions, tasks
from app.database import Base, engine, get_db
from app.policy import evaluate_action_policy, load_policy, save_policy
from app.schemas.events import AgentHeartbeat, ApprovalDecision, EventCreate, SessionLogin
from app.ws import manager

def repair_cp437_mojibake(value: str | None) -> str | None:
    """Repair UTF-8 text mistakenly decoded as CP437 in OpenCode event titles."""
    if value is None or not any(marker in value for marker in ("├", "┬")):
        return value
    try:
        candidate = value.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return value
    if candidate == value or any(marker in candidate for marker in ("├", "┬", "�")):
        return value
    return candidate


Base.metadata.create_all(bind=engine)


def ensure_agent_heartbeat_column() -> None:
    """Add the heartbeat timestamp to existing SQLite databases safely."""
    inspector = inspect(engine)
    if "agents" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("agents")}
    with engine.begin() as connection:
        if "last_heartbeat" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN last_heartbeat DATETIME"))
        if "capabilities" not in columns:
            connection.execute(text("ALTER TABLE agents ADD COLUMN capabilities JSON NOT NULL DEFAULT '[]'"))


ensure_agent_heartbeat_column()


def ensure_event_session_column() -> None:
    """Add the optional session link to existing event tables without data loss."""
    inspector = inspect(engine)
    if "events" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("events")}
    with engine.begin() as connection:
        if "session_id" not in columns:
            connection.execute(text("ALTER TABLE events ADD COLUMN session_id VARCHAR"))
        connection.execute(
            text("CREATE INDEX IF NOT EXISTS ix_events_session_id ON events (session_id)")
        )


ensure_event_session_column()

def ensure_session_usage_columns() -> None:
    """Add newly reported token categories to existing session databases."""
    inspector = inspect(engine)
    if "agent_sessions" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("agent_sessions")}
    with engine.begin() as connection:
        if "reasoning_tokens" not in columns:
            connection.execute(
                text("ALTER TABLE agent_sessions ADD COLUMN reasoning_tokens INTEGER")
            )


ensure_session_usage_columns()

for env_path in (
    Path(__file__).resolve().parents[1] / ".env",
    Path(__file__).resolve().parents[3] / ".env",
):
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

API_KEY = os.getenv("ACC_API_KEY", "").strip()
SESSION_COOKIE = "acc_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
ACTIVE_SESSIONS: dict[str, float] = {}


def verify_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None),
    acc_session: str | None = Cookie(default=None),
):
    if not API_KEY or API_KEY == "coloque-sua-chave-secreta-aqui":
        raise HTTPException(status_code=503, detail="ACC_API_KEY not configured on server")

    if x_api_key and secrets.compare_digest(x_api_key, API_KEY):
        return "api_key"

    expires_at = ACTIVE_SESSIONS.get(acc_session or "")
    if not expires_at or expires_at <= time.time():
        ACTIVE_SESSIONS.pop(acc_session or "", None)
        raise HTTPException(status_code=401, detail="Authentication required")

    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        host = request.headers.get("host")
        if not origin or urlsplit(origin).netloc != host:
            raise HTTPException(status_code=403, detail="Invalid request origin")

    return "browser_session"


WEB_INDEX = Path(__file__).resolve().parents[2] / "web" / "index.html"
WEB_ASSETS = Path(__file__).resolve().parents[2] / "web" / "assets"

app = FastAPI(title="COSMOS Core", version="0.6.0")
app.mount("/assets", StaticFiles(directory=WEB_ASSETS, check_dir=False), name="assets")
app.include_router(tasks.router, dependencies=[Depends(verify_api_key)])
app.include_router(sessions.router, dependencies=[Depends(verify_api_key)])
app.add_api_route(
    "/api/v1/integrations/local-models",
    integrations.local_model_servers,
    methods=["GET"],
    dependencies=[Depends(verify_api_key)],
    tags=["integrations"],
)


@app.get("/")
def serve_ui():
    html = WEB_INDEX.read_text(encoding="utf-8")
    html = html.replace(
        "<title>ACC — Agent Control Center (Simulação Local)</title>",
        "<title>COSMOS — Agent Control Center</title>",
    )
    html = html.replace("</body>", "\n<style>\n#acc-auth-overlay{position:fixed;inset:0;z-index:99999;display:flex;align-items:center;justify-content:center;padding:24px;background:rgba(8,10,12,.97);font-family:Inter,-apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif;color:#f2f4f0}\n#acc-auth-overlay[hidden]{display:none}\n#acc-auth-card{width:min(420px,100%);padding:30px;background:#16191d;border:1px solid #343b46;border-radius:4px;box-shadow:0 24px 80px rgba(0,0,0,.45)}\n#acc-auth-mark{display:flex;align-items:center;gap:12px;margin-bottom:30px}\n#acc-auth-symbol{width:40px;height:40px;display:block;flex:none}#acc-auth-symbol img{display:block;width:100%;height:100%;object-fit:contain}\n\n#acc-auth-brand{font:700 14px/1.2 Consolas,monospace;letter-spacing:.12em}\n#acc-auth-kicker{margin:0 0 8px;color:#A9B5FF;font:600 10px Consolas,monospace;letter-spacing:.12em;text-transform:uppercase}\n#acc-auth-title{margin:0 0 8px;font-size:24px;line-height:1.2}\n#acc-auth-copy{margin:0 0 24px;color:#9aa3ae;font-size:13px;line-height:1.6}\n#acc-auth-form label{display:block;margin-bottom:7px;color:#c4cbd2;font-size:11px;font-weight:600}\n#acc-auth-key{width:100%;height:42px;padding:0 12px;background:#0f1215;border:1px solid #343b46;border-radius:3px;color:#f2f4f0;font:13px Consolas,monospace;outline:none}\n#acc-auth-key:focus{border-color:#8495FF}\n#acc-auth-submit{width:100%;height:40px;margin-top:12px;border:1px solid #8495FF;border-radius:3px;background:#8495FF;color:#080A10;font-size:12px;font-weight:700;cursor:pointer}\n#acc-auth-submit:disabled{opacity:.6;cursor:wait}\n#acc-auth-status{min-height:18px;margin:12px 0 0;color:#e5a93b;font-size:11px;line-height:1.5}\n#acc-auth-foot{margin-top:22px;padding-top:14px;border-top:1px solid #262b33;color:#68717c;font:10px Consolas,monospace;letter-spacing:.04em}\n#acc-logout{position:fixed;z-index:9998;top:8px;right:10px;padding:5px 9px;border:1px solid #343b46;border-radius:3px;background:#16191d;color:#9aa3ae;font:11px Consolas,monospace;cursor:pointer}\n#acc-logout:hover{border-color:#8495FF;color:#F4F6FA}\n@media(max-width:520px){#acc-auth-card{padding:22px}}\n</style>\n<div id=\"acc-auth-overlay\" role=\"dialog\" aria-modal=\"true\" aria-labelledby=\"acc-auth-title\">\n  <div id=\"acc-auth-card\">\n    <div id=\"acc-auth-mark\"><div id=\"acc-auth-symbol\"><img src=\"/assets/orchestrators/Cosmos.webp\" alt=\"COSMOS\"></div><div id=\"acc-auth-brand\">COSMOS</div></div>\n    <p id=\"acc-auth-kicker\">Acesso protegido</p>\n    <h1 id=\"acc-auth-title\">Entre no COSMOS.</h1>\n    <p id=\"acc-auth-copy\">Informe a chave local configurada neste computador para acessar seu painel.</p>\n    <form id=\"acc-auth-form\">\n      <label for=\"acc-auth-key\">CHAVE DE ACESSO</label>\n      <input id=\"acc-auth-key\" name=\"api_key\" type=\"password\" autocomplete=\"off\" spellcheck=\"false\" required minlength=\"16\" maxlength=\"256\" placeholder=\"Cole sua chave de acesso\">\n      <button id=\"acc-auth-submit\" type=\"submit\">Acessar painel</button>\n      <p id=\"acc-auth-status\" role=\"status\" aria-live=\"polite\"></p>\n    </form>\n    <div id=\"acc-auth-foot\">SESSÃO PRIVADA · EXPIRA EM 8 HORAS</div>\n  </div>\n</div>\n<button id=\"acc-logout\" type=\"button\" hidden>Sair</button>\n<script>\n(function(){\n  const overlay=document.getElementById(\"acc-auth-overlay\");\n  const form=document.getElementById(\"acc-auth-form\");\n  const keyInput=document.getElementById(\"acc-auth-key\");\n  const submit=document.getElementById(\"acc-auth-submit\");\n  const status=document.getElementById(\"acc-auth-status\");\n  const logout=document.getElementById(\"acc-logout\");\n  if(!overlay||!form||!keyInput||!submit||!status||!logout)return;\n  function showLogin(message){\n    overlay.hidden=false;\n    logout.hidden=true;\n    status.textContent=message||\"\";\n    keyInput.focus();\n  }\n  function showApp(){\n    overlay.hidden=true;\n    logout.hidden=false;\n  }\n  async function checkSession(){\n    try{\n      const response=await fetch(\"/api/v1/session\",{credentials:\"same-origin\",cache:\"no-store\"});\n      if(response.ok){showApp();return;}\n      showLogin(\"Sua sessão expirou ou ainda não foi iniciada.\");\n    }catch(error){\n      showLogin(\"Não foi possível conectar ao ACC. Verifique se o servidor está ativo.\");\n    }\n  }\n  form.addEventListener(\"submit\",async function(event){\n    event.preventDefault();\n    const apiKey=keyInput.value.trim();\n    if(apiKey.length<16){status.textContent=\"A chave informada é muito curta.\";return;}\n    submit.disabled=true;\n    submit.textContent=\"Validando...\";\n    status.textContent=\"\";\n    try{\n      const response=await fetch(\"/api/v1/session\",{\n        method:\"POST\",\n        credentials:\"same-origin\",\n        headers:{\"Content-Type\":\"application/json\"},\n        body:JSON.stringify({api_key:apiKey})\n      });\n      const data=await response.json().catch(function(){return {};});\n      keyInput.value=\"\";\n      if(!response.ok){\n        status.textContent=response.status===401?\"Chave incorreta. Confira e tente novamente.\":(data.detail||\"Não foi possível iniciar a sessão.\");\n        return;\n      }\n      await checkSession();\n    }catch(error){\n      keyInput.value=\"\";\n      status.textContent=\"Falha de conexão. Confira se o ACC está em execução.\";\n    }finally{\n      submit.disabled=false;\n      submit.textContent=\"Acessar painel\";\n    }\n  });\n  logout.addEventListener(\"click\",async function(){\n    try{await fetch(\"/api/v1/session\",{method:\"DELETE\",credentials:\"same-origin\"});}\n    finally{showLogin(\"Sessão encerrada.\");}\n  });\n  checkSession();\n})();\n</script>\n" + "</body>", 1)
    html = html.replace("</body>", '<script src="/assets/acc-real-tasks.js"></script>\n<script src="/assets/acc-sessions.js"></script>\n<script src="/assets/cosmos-local-models.js"></script>\n</body>', 1)
    return HTMLResponse(content=html)


@app.get("/manifest.json")
def serve_manifest():
    return FileResponse(Path(__file__).resolve().parents[2] / "web" / "manifest.json")


@app.get("/health")
def health_check() -> dict:
    return {
        "status": "ok",
        "service": "cosmos-core",
        "version": "0.6.0",
        "ws_clients": len(manager.active_connections),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/v1/session")
def create_browser_session(body: SessionLogin, request: Request, response: Response) -> dict:
    if not API_KEY or API_KEY == "coloque-sua-chave-secreta-aqui":
        raise HTTPException(status_code=503, detail="ACC_API_KEY not configured on server")
    if not secrets.compare_digest(body.api_key, API_KEY):
        raise HTTPException(status_code=401, detail="Invalid API key")

    token = secrets.token_urlsafe(32)
    ACTIVE_SESSIONS[token] = time.time() + SESSION_TTL_SECONDS
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/",
    )
    return {"authenticated": True, "expires_in": SESSION_TTL_SECONDS}


@app.get("/api/v1/session", dependencies=[Depends(verify_api_key)])
def check_browser_session() -> dict:
    return {"authenticated": True}


@app.delete("/api/v1/session")
def delete_browser_session(
    response: Response,
    acc_session: str | None = Cookie(default=None),
) -> dict:
    ACTIVE_SESSIONS.pop(acc_session or "", None)
    response.delete_cookie(key=SESSION_COOKIE, path="/", httponly=True, samesite="strict")
    return {"authenticated": False}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    token = websocket.cookies.get(SESSION_COOKIE)
    expires_at = ACTIVE_SESSIONS.get(token or "")
    if not expires_at or expires_at <= time.time():
        ACTIVE_SESSIONS.pop(token or "", None)
        await websocket.close(code=1008, reason="Authentication required")
        return

    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/api/v1/policies", dependencies=[Depends(verify_api_key)])
def get_policies() -> dict[str, Any]:
    return load_policy()


@app.put("/api/v1/policies", dependencies=[Depends(verify_api_key)])
async def update_policies(body: dict[str, Any]) -> dict[str, Any]:
    updated = save_policy(body)
    await manager.broadcast({"type": "state_updated", "event_type": "policy.updated"})
    return updated


@app.post("/api/v1/events", status_code=201, dependencies=[Depends(verify_api_key)])
async def ingest_event(event_in: EventCreate, db: Session = Depends(get_db)) -> dict:
    existing_event = (
        db.query(models.Event)
        .filter(models.Event.event_id == event_in.event_id)
        .first()
    )
    if existing_event is not None:
        if existing_event.agent_id != event_in.agent_id:
            raise HTTPException(status_code=409, detail="Event ID already belongs to another agent")
        return {
            "accepted": True,
            "event_id": existing_event.event_id,
            "session_id": existing_event.session_id,
            "approval_id": None,
            "auto_approved": False,
            "policy_reason": None,
            "duplicate": True,
        }

    now = datetime.now(timezone.utc)
    approval_id = None
    auto_approved = False
    policy_reason = None
    broadcast_type = event_in.event_type
    event_title_source = (
        repair_cp437_mojibake(event_in.title)
        if event_in.agent_id == "opencode"
        else event_in.title
    )

    linked_session = None
    if event_in.session_id:
        linked_session = (
            db.query(models.AgentSession)
            .filter(
                models.AgentSession.id == event_in.session_id,
                models.AgentSession.agent_id == event_in.agent_id,
            )
            .first()
        )
        if linked_session is None:
            raise HTTPException(status_code=404, detail="Session not found for this agent")

    event_title_source = (
        sessions._repair_cp437_mojibake(event_in.title)
        if event_in.agent_id == "opencode"
        else event_in.title
    )

    if event_in.event_type == "approval.required":
        requires_human, policy_reason = evaluate_action_policy(
            title=event_title_source,
            description=event_in.description,
            severity=event_in.severity,
            payload=event_in.payload,
            agent_id=event_in.agent_id,
        )
        auto_approved = not requires_human

    agent = db.query(models.Agent).filter(models.Agent.id == event_in.agent_id).first()
    next_status = "online"
    if event_in.event_type == "approval.required" and not auto_approved:
        next_status = "blocked"
    elif event_in.event_type == "error.raised":
        next_status = "error"

    if not agent:
        agent = models.Agent(
            id=event_in.agent_id,
            name=event_in.agent_name,
            status=next_status,
            last_seen=now,
        )
        db.add(agent)
    else:
        agent.name = event_in.agent_name
        agent.last_seen = now
        agent.status = next_status

    enriched_payload = dict(event_in.payload or {})
    if policy_reason:
        enriched_payload["_policy_reason"] = policy_reason
        enriched_payload["_auto_approved"] = auto_approved

    event_title = (
        f"[AUTO-APROVADO] {event_title_source}"
        if auto_approved
        else event_title_source
    )

    db_event = models.Event(
        event_id=event_in.event_id,
        agent_id=event_in.agent_id,
        agent_name=event_in.agent_name,
        event_type=event_in.event_type,
        severity=event_in.severity,
        title=event_title,
        payload=enriched_payload,
        timestamp=event_in.timestamp,
        session_id=event_in.session_id,
    )
    db.add(db_event)
    if linked_session is not None:
        current_activity = linked_session.last_activity_at
        event_time = event_in.timestamp
        if current_activity is not None and current_activity.tzinfo is None:
            current_activity = current_activity.replace(tzinfo=timezone.utc)
        if event_time.tzinfo is None:
            event_time = event_time.replace(tzinfo=timezone.utc)
        if current_activity is None or event_time > current_activity:
            linked_session.last_activity_at = event_time

    if event_in.event_type == "approval.required":
        approval_id = str(uuid4())
        db_approval = models.Approval(
            id=approval_id,
            event_id=event_in.event_id,
            agent_id=event_in.agent_id,
            agent_name=event_in.agent_name,
            title=event_in.title,
            description=event_in.description or policy_reason,
            payload=enriched_payload,
            status="auto_approved" if auto_approved else "pending",
            decided_at=now if auto_approved else None,
        )
        db.add(db_approval)
        if auto_approved:
            broadcast_type = "approval.auto_approved"

    db.commit()
    await manager.broadcast(
        {
            "type": "state_updated",
            "event_type": broadcast_type,
            "agent_id": event_in.agent_id,
            "agent_name": event_in.agent_name,
            "title": event_in.title,
            "severity": event_in.severity,
            "approval_id": approval_id,
            "auto_approved": auto_approved,
            "policy_reason": policy_reason,
        }
    )
    return {
        "accepted": True,
        "event_id": event_in.event_id,
        "session_id": event_in.session_id,
        "approval_id": approval_id,
        "auto_approved": auto_approved,
        "policy_reason": policy_reason,
    }


def calculate_agent_presence(last_heartbeat: datetime | None, now: datetime | None = None) -> str:
    """Estimate connectivity from heartbeat only; task activity is not a health signal."""
    if last_heartbeat is None:
        return "unknown"

    reference = now or datetime.now(timezone.utc)
    seen = last_heartbeat
    if seen.tzinfo is None:
        seen = seen.replace(tzinfo=timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)

    age_seconds = max(0, (reference - seen).total_seconds())
    if age_seconds <= 90:
        return "online"
    if age_seconds <= 180:
        return "inactive"
    return "offline"


@app.post("/api/v1/agents/heartbeat", dependencies=[Depends(verify_api_key)])
async def agent_heartbeat(heartbeat: AgentHeartbeat, db: Session = Depends(get_db)) -> dict:
    now = datetime.now(timezone.utc)
    agent = db.query(models.Agent).filter(models.Agent.id == heartbeat.agent_id).first()
    if not agent:
        agent = models.Agent(
            id=heartbeat.agent_id,
            name=heartbeat.agent_name,
            status="online",
            last_seen=None,
            last_heartbeat=now,
            capabilities=heartbeat.capabilities or [],
        )
        db.add(agent)
    else:
        agent.name = heartbeat.agent_name
        agent.last_heartbeat = now
        if heartbeat.capabilities is not None:
            agent.capabilities = heartbeat.capabilities[:40]

    db.commit()
    await manager.broadcast({
        "type": "state_updated",
        "event_type": "agent.heartbeat",
        "agent_id": agent.id,
        "agent_name": agent.name,
    })
    return {
        "accepted": True,
        "agent_id": agent.id,
        "received_at": now.isoformat(),
    }


@app.get("/api/v1/agents", dependencies=[Depends(verify_api_key)])
def list_agents(db: Session = Depends(get_db)) -> list[dict]:
    agents = db.query(models.Agent).order_by(models.Agent.last_seen.desc()).all()
    return [
        {
            "id": a.id,
            "name": a.name,
            "status": a.status,
            "presence": calculate_agent_presence(a.last_heartbeat),
            "last_seen": a.last_seen.isoformat() if a.last_seen else None,
            "last_heartbeat": a.last_heartbeat.isoformat() if a.last_heartbeat else None,
            "capabilities": a.capabilities or [],
        }
        for a in agents
    ]

@app.post("/api/v1/agents/{agent_id}/resolve", dependencies=[Depends(verify_api_key)])
async def resolve_agent_error(agent_id: str, db: Session = Depends(get_db)) -> dict:
    agent = db.query(models.Agent).filter(models.Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    now = datetime.now(timezone.utc)
    agent.status = "online"
    agent.last_seen = now
    db.add(
        models.Event(
            event_id=str(uuid4()),
            agent_id=agent.id,
            agent_name=agent.name,
            event_type="task.completed",
            severity="info",
            title=f"Incidente resolvido pelo operador — {agent.name}",
            payload={"resolved_by": "human"},
            timestamp=now,
        )
    )
    db.commit()
    await manager.broadcast({"type": "state_updated", "event_type": "agent.resolved"})
    return {"id": agent.id, "status": agent.status}


@app.get("/api/v1/events", dependencies=[Depends(verify_api_key)])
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
            "session_id": e.session_id,
        }
        for e in events
    ]


@app.get("/api/v1/approvals", dependencies=[Depends(verify_api_key)])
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


@app.get("/api/v1/approvals/{approval_id}", dependencies=[Depends(verify_api_key)])
def get_approval(approval_id: str, db: Session = Depends(get_db)) -> dict:
    ap = db.query(models.Approval).filter(models.Approval.id == approval_id).first()
    if not ap:
        raise HTTPException(status_code=404, detail="Approval not found")
    return {
        "id": ap.id,
        "status": ap.status,
        "decided_at": ap.decided_at.isoformat() if ap.decided_at else None,
    }


@app.post("/api/v1/approvals/{approval_id}/decide", dependencies=[Depends(verify_api_key)])
async def decide_approval(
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
    await manager.broadcast({"type": "state_updated", "event_type": "approval.decided"})

    return {
        "id": approval.id,
        "status": approval.status,
        "decided_at": approval.decided_at.isoformat(),
    }
