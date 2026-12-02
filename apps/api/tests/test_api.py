import os
import sys
from pathlib import Path

API_DIR = Path(__file__).resolve().parents[1]
if str(API_DIR) not in sys.path:
    sys.path.insert(0, str(API_DIR))

TEST_API_KEY = "test-secret-key-ci"
os.environ["ACC_API_KEY"] = TEST_API_KEY

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main as main_module
from app.database import Base, get_db

main_module.API_KEY = TEST_API_KEY

engine_test = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


main_module.app.dependency_overrides[get_db] = override_get_db
client = TestClient(main_module.app)
AUTH_HEADERS = {"X-API-Key": TEST_API_KEY}


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)
    yield


def test_health_check():
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


def test_ingest_event_requires_valid_api_key():
    payload = {
        "agent_id": "agent-sec-01",
        "agent_name": "Agente Teste",
        "event_type": "task.started",
        "title": "Tentativa sem chave",
    }
    resp_missing = client.post("/api/v1/events", json=payload)
    assert resp_missing.status_code == 401

    resp_wrong = client.post(
        "/api/v1/events",
        json=payload,
        headers={"X-API-Key": "chave-invalida"},
    )
    assert resp_wrong.status_code == 401


def test_human_in_the_loop_approval_flow():
    # 1. Agente solicita aprovação crítica
    create_resp = client.post(
        "/api/v1/events",
        headers=AUTH_HEADERS,
        json={
            "agent_id": "sales-01",
            "agent_name": "Agente Prospecção",
            "event_type": "approval.required",
            "severity": "high",
            "title": "Enviar 15 e-mails comerciais",
            "description": "Aguardando validação humana",
            "payload": {"lote": 15},
        },
    )
    assert create_resp.status_code == 201
    approval_id = create_resp.json()["approval_id"]
    assert approval_id is not None

    # 2. Agente deve estar com status 'blocked'
    agents = client.get("/api/v1/agents").json()
    assert agents[0]["id"] == "sales-01"
    assert agents[0]["status"] == "blocked"

    # 3. Polling do agente confirma status 'pending'
    poll_pending = client.get(f"/api/v1/approvals/{approval_id}", headers=AUTH_HEADERS)
    assert poll_pending.status_code == 200
    assert poll_pending.json()["status"] == "pending"

    # 4. Operador aprova no painel
    decide_resp = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "approved"},
    )
    assert decide_resp.status_code == 200
    assert decide_resp.json()["status"] == "approved"

    # 5. Polling confirma 'approved' e agente volta para 'online'
    poll_approved = client.get(f"/api/v1/approvals/{approval_id}", headers=AUTH_HEADERS)
    assert poll_approved.json()["status"] == "approved"

    agents_after = client.get("/api/v1/agents").json()
    assert agents_after[0]["status"] == "online"

    # 6. Decisão duplicada deve ser bloqueada
    duplicate_resp = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "rejected"},
    )
    assert duplicate_resp.status_code == 400


def test_human_in_the_loop_rejection_flow():
    create_resp = client.post(
        "/api/v1/events",
        headers=AUTH_HEADERS,
        json={
            "agent_id": "deploy-01",
            "agent_name": "Agente Deploy",
            "event_type": "approval.required",
            "title": "Publicar release em produção",
        },
    )
    approval_id = create_resp.json()["approval_id"]

    decide_resp = client.post(
        f"/api/v1/approvals/{approval_id}/decide",
        json={"decision": "rejected"},
    )
    assert decide_resp.status_code == 200
    assert decide_resp.json()["status"] == "rejected"

    events = client.get("/api/v1/events").json()
    assert any(e["event_type"] == "error.raised" for e in events)
