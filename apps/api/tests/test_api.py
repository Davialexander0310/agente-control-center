import os

os.environ["ACC_API_KEY"] = "test-secret-key"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import main
from app.database import Base, get_db

main.API_KEY = "test-secret-key"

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
HEADERS = {"X-API-Key": "test-secret-key"}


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
    res = client.post("/api/v1/agents/worker-err/resolve")
    assert res.status_code == 200
    assert res.json()["status"] == "online"
