import os

os.environ["ACC_API_KEY"] = "test-secret-key-123"

from fastapi.testclient import TestClient

from app import main
from app.database import get_db
from tests.test_api import TestingSessionLocal, override_get_db

main.API_KEY = "test-secret-key-123"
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
            "reasoning_tokens": 40,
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
    assert created["usage"]["reasoning_tokens"] == 40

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
    second_payload.pop("started_at")
    second_payload.pop("display_name")
    second_payload.pop("project_name")
    second = client.post("/api/v1/sessions", headers=HEADERS, json=second_payload)

    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["status"] == "idle"
    assert second.json()["started_at"] == first.json()["started_at"]
    assert second.json()["display_name"] == "Sessão de implementação"
    assert second.json()["project_name"] == "Projeto ACC"
    assert second.json()["usage"]["input_tokens"] == 1500
    assert second.json()["usage"]["cache_read_tokens"] == 500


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


def test_events_can_be_linked_to_session_and_listed_chronologically():
    created = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    assert created.status_code == 200
    session = created.json()
    session_id = session["id"]

    first_event = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "session-test-agent",
            "agent_name": "Agente de teste",
            "session_id": session_id,
            "event_type": "task.started",
            "title": "Iniciou implementação",
            "timestamp": "2026-12-09T10:06:00Z",
        },
    )
    second_event = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "session-test-agent",
            "agent_name": "Agente de teste",
            "session_id": session_id,
            "event_type": "task.completed",
            "title": "Concluiu implementação",
            "timestamp": "2026-12-09T10:08:00Z",
        },
    )

    assert first_event.status_code == second_event.status_code == 201
    assert first_event.json()["session_id"] == session_id

    timeline = client.get(f"/api/v1/sessions/{session_id}/events", headers=HEADERS)
    assert timeline.status_code == 200
    assert [item["title"] for item in timeline.json()] == [
        "Iniciou implementação",
        "Concluiu implementação",
    ]
    assert all(item["session_id"] == session_id for item in timeline.json())

    refreshed = client.get(f"/api/v1/sessions/{session_id}", headers=HEADERS)
    assert refreshed.status_code == 200
    assert refreshed.json()["last_activity_at"].startswith("2026-12-09T10:08:00")


def test_event_cannot_be_linked_to_another_agents_session():
    created = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    session_id = created.json()["id"]

    response = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "different-agent",
            "agent_name": "Outro agente",
            "session_id": session_id,
            "event_type": "task.started",
            "title": "Evento não autorizado",
        },
    )
    assert response.status_code == 404


def test_events_without_session_remain_backward_compatible():
    response = client.post(
        "/api/v1/events",
        headers=HEADERS,
        json={
            "agent_id": "legacy-event-agent",
            "agent_name": "Agente legado",
            "event_type": "task.started",
            "title": "Evento sem sessão",
        },
    )
    assert response.status_code == 201
    listed = client.get("/api/v1/events", headers=HEADERS)
    event = next(item for item in listed.json() if item["event_id"] == response.json()["event_id"])
    assert event["session_id"] is None


def test_event_ingestion_is_idempotent_for_same_source_event_id():
    created = client.post("/api/v1/sessions", headers=HEADERS, json=session_payload())
    session_id = created.json()["id"]
    payload = {
        "event_id": "opencode:source-event-123",
        "agent_id": "session-test-agent",
        "agent_name": "Agente de teste",
        "session_id": session_id,
        "event_type": "task.completed",
        "title": "Ciclo de execução concluído",
        "timestamp": "2026-12-09T10:08:00Z",
    }

    first = client.post("/api/v1/events", headers=HEADERS, json=payload)
    second = client.post("/api/v1/events", headers=HEADERS, json=payload)

    assert first.status_code == second.status_code == 201
    assert first.json()["event_id"] == second.json()["event_id"]
    assert second.json()["duplicate"] is True
    timeline = client.get(f"/api/v1/sessions/{session_id}/events", headers=HEADERS)
    assert len(timeline.json()) == 1
    assert timeline.json()[0]["title"] == "Ciclo de execução concluído"


def test_get_missing_session_returns_404():
    response = client.get("/api/v1/sessions/missing", headers=HEADERS)
    assert response.status_code == 404

def test_opencode_display_name_repairs_cp437_mojibake_on_ingest():
    response = client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=session_payload(
            provider="opencode",
            external_session_id="opencode-mojibake-session",
            agent_id="session-test-opencode",
            display_name="Sess├úo OpenCode",
        ),
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Sessão OpenCode"


def test_metadata_only_upsert_preserves_existing_status_and_updates_usage():
    created = client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=session_payload(status="active"),
    )
    session_id = created.json()["id"]

    metadata_update = {
        "provider": "custom-agent",
        "external_session_id": "session-123",
        "agent_id": "session-test-agent",
        "agent_name": "Agente de teste",
        "last_activity_at": "2026-12-09T10:06:00Z",
        "model": "provider/model-new",
        "usage": {"input_tokens": 2400, "output_tokens": 700},
    }
    updated = client.post(
        "/api/v1/sessions",
        headers=HEADERS,
        json=metadata_update,
    )

    assert updated.status_code == 200
    assert updated.json()["id"] == session_id
    assert updated.json()["status"] == "active"
    assert updated.json()["model"] == "provider/model-new"
    assert updated.json()["usage"]["input_tokens"] == 2400
    assert updated.json()["usage"]["output_tokens"] == 700
    assert updated.json()["usage"]["reasoning_tokens"] == 40
    assert updated.json()["usage"]["cache_read_tokens"] == 500
