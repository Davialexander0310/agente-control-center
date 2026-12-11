import os

os.environ["ACC_API_KEY"] = "test-secret-key-123"

from fastapi.testclient import TestClient

from app import integrations, main

main.API_KEY = "test-secret-key-123"
client = TestClient(main.app)
HEADERS = {"X-API-Key": "test-secret-key-123"}


def test_local_model_discovery_requires_authentication():
    response = client.get("/api/v1/integrations/local-models")
    assert response.status_code == 401


def test_local_model_discovery_normalizes_local_runtimes(monkeypatch):
    def fake_get_json(url):
        if url.endswith("/api/tags"):
            return {
                "models": [{
                    "name": "qwen2.5:3b",
                    "size": 2_000_000_000,
                    "modified_at": "2026-12-01T10:00:00Z",
                    "details": {
                        "family": "qwen2",
                        "parameter_size": "3B",
                        "quantization_level": "Q4_K_M",
                    },
                }]
            }
        if url.endswith("/api/ps"):
            return {
                "models": [{
                    "name": "qwen2.5:3b",
                    "size": 2_000_000_000,
                    "size_vram": 1_500_000_000,
                }]
            }
        if ":1234/" in url:
            return {"data": [{"id": "local-model"}]}
        if ":8080/" in url:
            return {"data": []}
        return None

    monkeypatch.setattr(integrations, "_get_json", fake_get_json)
    response = client.get("/api/v1/integrations/local-models", headers=HEADERS)

    assert response.status_code == 200
    payload = response.json()
    assert [item["id"] for item in payload["providers"]] == [
        "ollama", "lm-studio", "llama-cpp"
    ]
    ollama = payload["providers"][0]
    assert ollama["status"] == "online"
    assert ollama["models"][0]["id"] == "qwen2.5:3b"
    assert ollama["models"][0]["parameter_size"] == "3B"
    assert ollama["running_models"][0]["size_vram_bytes"] == 1_500_000_000
    assert payload["providers"][1]["models"][0]["id"] == "local-model"
    assert payload["providers"][2]["models"] == []


def test_local_model_discovery_reports_offline_without_failing(monkeypatch):
    requested_urls = []

    def fake_get_json(url):
        requested_urls.append(url)
        return None

    monkeypatch.setattr(integrations, "_get_json", fake_get_json)
    response = client.get("/api/v1/integrations/local-models", headers=HEADERS)

    assert response.status_code == 200
    assert all(item["status"] == "offline" for item in response.json()["providers"])
    assert requested_urls
    assert all(url.startswith("http://127.0.0.1:") for url in requested_urls)
    assert all("/api/" in url or "/v1/models" in url for url in requested_urls)
