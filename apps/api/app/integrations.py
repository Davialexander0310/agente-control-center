"""Read-only discovery for local, free-to-run model servers.

Only loopback endpoints are queried. No prompts or model content are sent.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = build_opener(ProxyHandler({}), _NoRedirect())
_TIMEOUT_SECONDS = 0.8
_MAX_RESPONSE_BYTES = 1_000_000


def _get_json(url: str) -> dict | None:
    request = Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with _OPENER.open(request, timeout=_TIMEOUT_SECONDS) as response:
            raw = response.read(_MAX_RESPONSE_BYTES + 1)
        if len(raw) > _MAX_RESPONSE_BYTES:
            return None
        value = json.loads(raw.decode("utf-8"))
        return value if isinstance(value, dict) else None
    except (HTTPError, URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _ollama() -> dict:
    base = "http://127.0.0.1:11434"
    tags = _get_json(base + "/api/tags")
    if tags is None:
        return {
            "id": "ollama", "name": "Ollama", "status": "offline",
            "base_url": base, "models": [], "running_models": [],
            "message": "Servidor local não respondeu em 127.0.0.1:11434.",
        }

    models = []
    for item in tags.get("models", []) if isinstance(tags.get("models"), list) else []:
        if not isinstance(item, dict):
            continue
        details = item.get("details") if isinstance(item.get("details"), dict) else {}
        models.append({
            "id": str(item.get("name") or item.get("model") or "modelo desconhecido")[:200],
            "size_bytes": item.get("size") if isinstance(item.get("size"), int) else None,
            "modified_at": item.get("modified_at") if isinstance(item.get("modified_at"), str) else None,
            "family": str(details.get("family") or "")[:80] or None,
            "parameter_size": str(details.get("parameter_size") or "")[:40] or None,
            "quantization": str(details.get("quantization_level") or "")[:40] or None,
        })

    ps = _get_json(base + "/api/ps") or {}
    running = []
    for item in ps.get("models", []) if isinstance(ps.get("models"), list) else []:
        if not isinstance(item, dict):
            continue
        running.append({
            "id": str(item.get("name") or item.get("model") or "modelo desconhecido")[:200],
            "size_bytes": item.get("size") if isinstance(item.get("size"), int) else None,
            "size_vram_bytes": item.get("size_vram") if isinstance(item.get("size_vram"), int) else None,
            "expires_at": item.get("expires_at") if isinstance(item.get("expires_at"), str) else None,
        })

    return {
        "id": "ollama", "name": "Ollama", "status": "online", "base_url": base,
        "models": models, "running_models": running,
        "message": "Inventário e modelos carregados consultados diretamente no Ollama.",
    }


def _openai_compatible(provider_id: str, name: str, port: int) -> dict:
    base = f"http://127.0.0.1:{port}"
    payload = _get_json(base + "/v1/models")
    if payload is None:
        return {
            "id": provider_id, "name": name, "status": "offline",
            "base_url": base, "models": [], "running_models": [],
            "message": f"Servidor local não respondeu em 127.0.0.1:{port}.",
        }

    models = []
    for item in payload.get("data", []) if isinstance(payload.get("data"), list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        models.append({
            "id": item["id"][:200], "size_bytes": None, "modified_at": None,
            "family": None, "parameter_size": None, "quantization": None,
        })

    return {
        "id": provider_id, "name": name, "status": "online", "base_url": base,
        "models": models, "running_models": [],
        "message": "Modelos anunciados pelo endpoint local /v1/models. O servidor não informa quais estão carregados.",
    }


def local_model_servers() -> dict:
    """Return a safe, read-only snapshot of common local model runtimes."""
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "providers": [
            _ollama(),
            _openai_compatible("lm-studio", "LM Studio", 1234),
            _openai_compatible("llama-cpp", "llama.cpp server", 8080),
        ],
        "privacy": "Somente endpoints de loopback são consultados. Nenhum prompt, arquivo ou conteúdo de conversa é enviado.",
        "limitations": "Inventário de modelos não representa sessões de agentes. Tokens e custos não são inferidos quando o servidor não os fornece.",
    }
