import os

os.environ["ACC_API_KEY"] = "test-secret-key-123"

from fastapi.testclient import TestClient

from app import main
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db

main.API_KEY = "test-secret-key-123"
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


main.app.dependency_overrides[get_db] = override_get_db
client = TestClient(main.app)
HEADERS = {"X-API-Key": "test-secret-key-123"}


def setup_function():
    db = TestingSessionLocal()
    from app import models
    db.query(models.AgentSession).delete()
    db.query(models.Agent).filter(models.Agent.id.like("session-test-%")).delete()
    db.commit()
    db.close()


def session_payload(**overrides):
    payload = {
        "provider": "custom-agent",
        "external_session_id": "session-123",
        "agent_id": "session-test-agent",
        "agent_name": "Agente de teste",
        "display_name": "Sessão de implementação",
        "project_name": "Projeto ACC",
        "model": "model-example",
        "status": "active",
        "started_at": "2026-12-09T10:00:00Z",
        "last_activity_at": "2026-12-09T10:05:00Z",
        "usage": {
            "input_tokens": 1200,
            "output_tokens": 300,
            "cache_read_tokens": 500,
            "cache_write_tokens": 100,
        },
    }
    payload.update(overrides)
    return payload


def test_sessions_require_authentication():
    assert client.get("/api/v1/sessions").status_code == 401
    assert client.post("/api/v1/sessions", json=session_payload()).status_code == 401


def test_create_and_list_session_with_usage():
    response = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    assert response.status_code == 200
    created = response.json()
    assert created["provider"] == "custom-agent"
    assert created["project_name"] == "Projeto ACC"
    assert created["usage"]["input_tokens"] == 1200
    assert created["usage"]["output_tokens"] == 300

    listed = client.get("/api/v1/sessions", headers=HEADERS)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == created["id"]


def test_upsert_is_idempotent_for_provider_and_external_session_id():
    first = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    second_payload = session_payload(
        status="idle",
        last_activity_at="2026-12-09T10:10:00Z",
        usage={"input_tokens": 1500, "output_tokens": 450},
    )
    second = client.post("/api/v1/sessions", headers=HEADERS, json=second_payload)

    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["status"] == "idle"
    assert second.json()["usage"]["input_tokens"] == 1500
    assert second.json()["usage"]["cache_read_tokens"] is None


def test_same_external_id_can_exist_for_different_providers():
    first = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    second = client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=session_payload(provider="another-host"),
    )
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] != second.json()["id"]


def test_session_filters():
    client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=session_payload(
            external_session_id="session-456",
            provider="another-host",
            agent_id="session-test-agent-2",
            status="completed",
        ),
    )

    active = client.get("/api/v1/sessions?status=active", headers=HEADERS)
    other_provider = client.get(
        "/api/v1/sessions?provider=another-host",
        headers=HEADERS,
    )
    assert len(active.json()) == 1
    assert active.json()[0]["provider"] == "custom-agent"
    assert len(other_provider.json()) == 1
    assert other_provider.json()[0]["status"] == "completed"


def test_invalid_usage_and_unknown_fields_are_rejected():
    invalid_usage = session_payload(usage={"input_tokens": -1})
    assert client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=invalid_usage,
    ).status_code == 422

    extra_field = session_payload(prompt="do not collect prompt text")
    assert client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=extra_field,
    ).status_code == 422


def test_get_missing_session_returns_404():
    response = client.get("/api/v1/sessions/missing", headers=HEADERS)
    assert response.status_code == 404
