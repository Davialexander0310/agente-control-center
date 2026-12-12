import os

import pytest
from starlette.websockets import WebSocketDisconnect

os.environ["ACC_API_KEY"] = "test-secret-key-123"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db

main.API_KEY = "test-secret-key-123"

SQLALCHEMY_DATABASE_URL = "sqlite://"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


main.app.dependency_overrides[get_db] = override_get_db
client = TestClient(main.app)
HEADERS = {"X-API-Key": "test-secret-key-123"}


def test_health_check():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_rejects_missing_api_key():
    res = client.post(
        "/api/v1/events",
        json={
            "agent_id": "bot-1",
            "agent_name": "Bot Teste",
            "event_type": "task.started",
            "title": "Tentativa sem chave",
        },
    )
    assert res.status_code == 401


def test_opencode_event_title_repairs_cp437_mojibake():
    from app import models

    response = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "event_id": "opencode-mojibake-regression",
            "agent_id": "opencode",
            "agent_name": "OpenCode",
            "event_type": "session.started",
            "severity": "info",
            "title": "Sess├úo OpenCode criada",
        },
    )
    assert response.status_code == 201

    db = TestingSessionLocal()
    try:
        event = db.query(models.Event).filter(
            models.Event.event_id == "opencode-mojibake-regression"
        ).first()
        assert event is not None
        assert event.title == "Sessão OpenCode criada"
    finally:
        db.close()


def test_auto_approves_safe_routine():
    res = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "research-01",
            "agent_name": "Agente Pesquisa",
            "event_type": "approval.required",
            "severity": "info",
            "title": "Coletar metricas internas",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["auto_approved"] is True


def test_escalates_critical_action_and_decides():
    res = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "fin-01",
            "agent_name": "Agente Financeiro",
            "event_type": "approval.required",
            "severity": "high",
            "title": "Executar pagamento PIX de R$ 2.500,00",
            "payload": {"valor": 2500.0},
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["auto_approved"] is False
    approval_id = body["approval_id"]

    dec = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        headers=HEADERS,
        json={"decision": "approved"},
    )
    assert dec.status_code == 200
    assert dec.json()["status"] == "approved"


def test_error_raised_and_resolved():
    client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "worker-err",
            "agent_name": "Agente Worker",
            "event_type": "error.raised",
            "severity": "critical",
            "title": "Timeout na API externa",
        },
    )
    res = client.post("/api/v1/agents/worker-err/resolve", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["status"] == "online"


def test_private_routes_require_authentication():
    assert client.get("/api/v1/agents").status_code == 401
    assert client.get("/api/v1/events").status_code == 401
    assert client.get("/api/v1/approvals").status_code == 401
    assert client.get("/api/v1/policies").status_code == 401
    assert client.put("/api/v1/policies", json={}).status_code == 401
    assert client.post("/api/v1/agents/unknown/resolve").status_code == 401
    assert client.get("/api/v1/tasks").status_code == 401
    assert client.get("/api/v1/tasks/actions").status_code == 401
    assert client.post("/api/v1/tasks/unknown/cancel").status_code == 401


def test_browser_session_authenticates_private_routes():
    browser = TestClient(main.app)
    login = browser.post("/api/v1/session", json={"api_key": "test-secret-key-123"})
    assert login.status_code == 200
    assert "httponly" in login.headers.get("set-cookie", "").lower()
    assert browser.get("/api/v1/agents").status_code == 200
    assert browser.get("/api/v1/session").json()["authenticated"] is True
    assert browser.delete("/api/v1/session").status_code == 200
    assert browser.get("/api/v1/agents").status_code == 401


def test_browser_session_rejects_cross_origin_mutation():
    browser = TestClient(main.app)
    login = browser.post("/api/v1/session", json={"api_key": "test-secret-key-123"})
    assert login.status_code == 200
    response = browser.put(
        "/api/v1/policies",
        headers={"Origin": "https://attacker.example"},
        json={"require_human_on_unknown": True},
    )
    assert response.status_code == 403


def test_agent_presence_uses_heartbeat_age():
    from datetime import datetime, timedelta, timezone

    now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    assert main.calculate_agent_presence(now, now) == "online"
    assert main.calculate_agent_presence(now - timedelta(seconds=90), now) == "online"
    assert main.calculate_agent_presence(now - timedelta(seconds=91), now) == "inactive"
    assert main.calculate_agent_presence(now - timedelta(minutes=3), now) == "inactive"
    assert main.calculate_agent_presence(now - timedelta(minutes=3, seconds=1), now) == "offline"
    assert main.calculate_agent_presence(None, now) == "unknown"


def test_agent_presence_handles_naive_database_timestamps():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
    naive_seen = datetime(2026, 12, 6, 11, 59)
    assert main.calculate_agent_presence(naive_seen, now) == "online"


def test_agent_heartbeat_registers_and_refreshes_presence_without_changing_activity():
    from datetime import datetime, timedelta, timezone
    from app import models

    agent_id = "heartbeat-test-agent"
    old_activity = datetime.now(timezone.utc) - timedelta(days=2)
    db = TestingSessionLocal()
    db.add(models.Agent(id=agent_id, name="Agente Heartbeat", status="error", last_seen=old_activity))
    db.commit()
    db.close()

    first = client.post(
        "/api/v1/agents/heartbeat",
        headers=HEADERS,
        json={"agent_id": agent_id, "agent_name": "Agente Heartbeat"},
    )
    assert first.status_code == 200
    assert first.json()["accepted"] is True

    listed = client.get("/api/v1/agents", headers=HEADERS)
    agent = next(item for item in listed.json() if item["id"] == agent_id)
    assert agent["presence"] == "online"
    assert agent["status"] == "error"
    assert datetime.fromisoformat(agent["last_seen"]).date() == old_activity.date()
    assert datetime.fromisoformat(agent["last_heartbeat"]) is not None

    second = client.post(
        "/api/v1/agents/heartbeat",
        headers=HEADERS,
        json={"agent_id": agent_id, "agent_name": "Agente Heartbeat Atualizado"},
    )
    assert second.status_code == 200
    refreshed = client.get("/api/v1/agents", headers=HEADERS)
    agent = next(item for item in refreshed.json() if item["id"] == agent_id)
    assert agent["name"] == "Agente Heartbeat Atualizado"
    assert agent["presence"] == "online"
    assert agent["status"] == "error"


def test_agents_without_heartbeat_have_unknown_presence():
    from app import models

    db = TestingSessionLocal()
    db.add(models.Agent(id="legacy-no-heartbeat", name="Agente legado", status="online"))
    db.commit()
    db.close()

    response = client.get("/api/v1/agents", headers=HEADERS)
    agent = next(item for item in response.json() if item["id"] == "legacy-no-heartbeat")
    assert agent["presence"] == "unknown"
    assert agent["last_heartbeat"] is None


def test_agent_heartbeat_requires_authentication():
    response = client.post(
        "/api/v1/agents/heartbeat",
        json={"agent_id": "no-auth-agent", "agent_name": "Sem Autenticacao"},
    )
    assert response.status_code == 401


def test_executor_action_catalog_requires_authentication():
    assert client.get("/api/v1/tasks/actions").status_code == 401


def test_executor_action_catalog_lists_only_enabled_actions():
    response = client.get("/api/v1/tasks/actions", headers=HEADERS)
    assert response.status_code == 200
    actions = response.json()
    assert [action["id"] for action in actions] == [
        "open_notepad",
        "open_calculator",
        "open_browser",
        "get_system_info",
        "get_running_processes",
        "get_resource_usage",
        "capture_screen",
    ]
    assert all(action["requires_approval"] is True for action in actions)
    assert all(action["platforms"] == ["windows"] for action in actions)
    process_action = next(action for action in actions if action["id"] == "get_running_processes")
    assert process_action["risk"] == "medium"
    resource_action = next(action for action in actions if action["id"] == "get_resource_usage")
    assert resource_action["risk"] == "medium"
    screen_action = next(action for action in actions if action["id"] == "capture_screen")
    assert screen_action["risk"] == "high"
    assert screen_action["requires_approval"] is True


def test_executor_rejects_actions_not_in_catalog():
    response = client.post(
        "/api/v1/tasks",
        headers=HEADERS,
        json={"action": "run_arbitrary_command", "requested_by": "test"},
    )
    assert response.status_code == 422


def test_executor_task_requires_approval_before_claiming():
    from app import models

    db = TestingSessionLocal()
    if not db.query(models.Agent).filter(models.Agent.id == "pc-executor-01").first():
        db.add(models.Agent(
            id="pc-executor-01",
            name="ACC Windows Executor",
            status="online",
        ))
        db.commit()
    db.close()

    created = client.post(
        "/api/v1/tasks",
        headers=HEADERS,
        json={"action": "open_notepad", "requested_by": "test"},
    )
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending_approval"

    before_approval = client.get(
        "/api/v1/tasks/next/pc-executor-01",
        headers=HEADERS,
    )
    assert before_approval.status_code == 200
    assert before_approval.json()["task"] is None

    approved = client.post(
        f"/api/v1/tasks/{task['id']}/approve",
        headers=HEADERS,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "queued"

    claimed = client.get(
        "/api/v1/tasks/next/pc-executor-01",
        headers=HEADERS,
    )
    assert claimed.status_code == 200
    assert claimed.json()["task"]["status"] == "running"

    result = client.post(
        f"/api/v1/tasks/{task['id']}/result",
        headers=HEADERS,
        json={
            "agent_id": "pc-executor-01",
            "status": "completed",
            "output": "Teste de fluxo concluído.",
        },
    )
    assert result.status_code == 200
    assert result.json()["status"] == "completed"

def test_executor_task_can_be_cancelled_before_execution():
    created = client.post(
        "/api/v1/tasks",
        headers=HEADERS,
        json={"action": "open_notepad", "requested_by": "test"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    cancelled = client.post(f"/api/v1/tasks/{task_id}/cancel", headers=HEADERS)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    claim = client.get("/api/v1/tasks/next/pc-executor-01", headers=HEADERS)
    assert claim.status_code == 200
    assert claim.json()["task"] is None


def test_executor_running_task_cannot_be_cancelled():
    created = client.post(
        "/api/v1/tasks",
        headers=HEADERS,
        json={"action": "open_notepad", "requested_by": "test"},
    )
    task_id = created.json()["id"]
    approved = client.post(f"/api/v1/tasks/{task_id}/approve", headers=HEADERS)
    assert approved.status_code == 200
    claimed = client.get("/api/v1/tasks/next/pc-executor-01", headers=HEADERS)
    assert claimed.json()["task"]["status"] == "running"

    cancelled = client.post(f"/api/v1/tasks/{task_id}/cancel", headers=HEADERS)
    assert cancelled.status_code == 409
    assert client.get("/api/v1/tasks", headers=HEADERS).status_code == 200


def test_task_creation_registers_executor_agent_when_missing():
    from app import models

    db = TestingSessionLocal()
    db.query(models.Agent).filter(models.Agent.id == "pc-executor-01").delete()
    db.commit()
    db.close()

    response = client.post(
        "/api/v1/tasks",
        headers=HEADERS,
        json={"action": "get_system_info", "requested_by": "test"},
    )
    assert response.status_code == 201

    db = TestingSessionLocal()
    executor = db.query(models.Agent).filter(models.Agent.id == "pc-executor-01").first()
    assert executor is not None
    assert executor.name == "ACC Windows Executor"
    db.close()

def test_agent_heartbeat_persists_dynamic_capabilities():
    agent_id = "mcp-capability-agent"
    first = client.post(
        "/api/v1/agents/heartbeat",
        headers=HEADERS,
        json={
            "agent_id": agent_id,
            "agent_name": "Agente MCP",
            "capabilities": ["research", "summarization", "python"],
        },
    )
    assert first.status_code == 200

    listed = client.get("/api/v1/agents", headers=HEADERS)
    agent = next(item for item in listed.json() if item["id"] == agent_id)
    assert agent["capabilities"] == ["research", "summarization", "python"]

    refreshed = client.post(
        "/api/v1/agents/heartbeat",
        headers=HEADERS,
        json={"agent_id": agent_id, "agent_name": "Agente MCP atualizado"},
    )
    assert refreshed.status_code == 200

    listed = client.get("/api/v1/agents", headers=HEADERS)
    agent = next(item for item in listed.json() if item["id"] == agent_id)
    assert agent["capabilities"] == ["research", "summarization", "python"]




def test_opencode_event_titles_repair_cp437_mojibake():
    titles = [
        ("Sess" + chr(0xE3) + "o OpenCode criada",
         "opencode-mojibake-session-created"),
        ("Ciclo de execu" + chr(0xE7) + chr(0xE3) + "o OpenCode iniciado",
         "opencode-mojibake-cycle-started"),
        ("Ciclo de execu" + chr(0xE7) + chr(0xE3) + "o OpenCode conclu" + chr(0xED) + "do",
         "opencode-mojibake-cycle-completed"),
    ]

    for correct_title, event_id in titles:
        broken_title = correct_title.encode("utf-8").decode("cp437")

        res = client.post(
            "/api/v1/events",
            headers=HEADERS,
            json={
                "event_id": event_id,
                "agent_id": "opencode",
                "agent_name": "OpenCode",
                "event_type": "session.started",
                "severity": "info",
                "title": broken_title,
            },
        )

        assert res.status_code == 201

        events = client.get("/api/v1/events", headers=HEADERS).json()
        event = next(item for item in events if item["event_id"] == event_id)

        assert event["title"] == correct_title
