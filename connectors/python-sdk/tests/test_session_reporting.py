from pathlib import Path
import sys

SDK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SDK_ROOT))

from acc_client import ACCClient


def test_report_session_sends_common_provider_neutral_payload(monkeypatch):
    client = ACCClient(base_url="http://127.0.0.1:8000", api_key="test-key")
    captured = {}

    def fake_request(method, path, body=None):
        captured.update(method=method, path=path, body=body)
        return {"id": "session-id"}

    monkeypatch.setattr(client, "_request", fake_request)
    result = client.report_session(
        provider="custom-agent",
        external_session_id="external-123",
        agent_id="agent-01",
        agent_name="Agente de teste",
        status="active",
        project_name="Projeto local",
        usage={"input_tokens": 100, "output_tokens": 25},
    )

    assert result == {"id": "session-id"}
    assert captured["method"] == "POST"
    assert captured["path"] == "/api/v1/sessions"
    assert captured["body"]["provider"] == "custom-agent"
    assert captured["body"]["external_session_id"] == "external-123"
    assert captured["body"]["project_name"] == "Projeto local"
    assert captured["body"]["usage"] == {"input_tokens": 100, "output_tokens": 25}
    assert "model" not in captured["body"]
    assert "started_at" not in captured["body"]


def test_report_session_omits_usage_when_not_available(monkeypatch):
    client = ACCClient(base_url="http://127.0.0.1:8000", api_key="test-key")
    captured = {}

    def fake_request(method, path, body=None):
        captured["body"] = body
        return {"id": "session-id"}

    monkeypatch.setattr(client, "_request", fake_request)
    client.report_session(
        provider="another-host",
        external_session_id="external-456",
        agent_id="agent-02",
        agent_name="Outro agente",
    )

    assert "usage" not in captured["body"]



def test_emit_can_link_an_event_to_a_session(monkeypatch):
    client = ACCClient(base_url="http://127.0.0.1:8000", api_key="test-key")
    captured = {}

    def fake_request(method, path, body=None):
        captured.update(method=method, path=path, body=body)
        return {"accepted": True}

    monkeypatch.setattr(client, "_request", fake_request)
    result = client.emit(
        agent_id="agent-01",
        agent_name="Agente de teste",
        event_type="task.started",
        title="Iniciou tarefa",
        session_id="session-123",
    )

    assert result == {"accepted": True}
    assert captured["method"] == "POST"
    assert captured["path"] == "/api/v1/events"
    assert captured["body"]["session_id"] == "session-123"
