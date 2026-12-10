"""Cursor Hooks connector for the local Agent Control Center.

Only lifecycle metadata and tool names are sent. Prompts, command text, tool
inputs/outputs, file paths, and transcript contents are intentionally excluded.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROVIDER = "cursor"
AGENT_NAME = "Cursor (local)"
BASE_URL = os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
API_KEY = os.getenv("ACC_API_KEY", "").strip()
STATE_DIR = Path(os.getenv("ACC_CURSOR_STATE_DIR", str(Path.home() / ".acc" / "cursor")))
STATE_FILE = STATE_DIR / "state.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_state() -> dict[str, Any]:
    try:
        value = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def write_state(state: dict[str, Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = STATE_FILE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    temporary.replace(STATE_FILE)


def request(method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    if not API_KEY:
        raise RuntimeError("ACC_API_KEY não está configurada.")
    headers = {"X-API-Key": API_KEY, "Content-Type": "application/json"}
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=3) as response:
        raw = response.read().decode("utf-8")
    return json.loads(raw) if raw else {}


def identity(state: dict[str, Any]) -> str:
    agent_id = state.get("agent_id")
    if not isinstance(agent_id, str) or not agent_id:
        agent_id = f"cursor-{uuid.uuid4()}"
        state["agent_id"] = agent_id
    return agent_id


def project_name(payload: dict[str, Any]) -> str | None:
    roots = payload.get("workspace_roots")
    if not isinstance(roots, list) or not roots or not isinstance(roots[0], str):
        return None
    name = Path(roots[0].rstrip("/\\")).name
    return name[:160] or None


def ensure_session(payload: dict[str, Any], state: dict[str, Any]) -> tuple[str, str]:
    external_id = payload.get("conversation_id") or payload.get("session_id")
    if not isinstance(external_id, str) or not external_id.strip():
        raise ValueError("Hook do Cursor não informou conversation_id/session_id.")
    agent_id = identity(state)
    request("POST", "/api/v1/agents/heartbeat", {
        "agent_id": agent_id,
        "agent_name": AGENT_NAME,
        "capabilities": ["session-lifecycle", "tool-telemetry"],
    })
    session = request("POST", "/api/v1/sessions", {
        "provider": PROVIDER,
        "external_session_id": external_id,
        "agent_id": agent_id,
        "agent_name": AGENT_NAME,
        "display_name": "Sessão do Cursor",
        "project_name": project_name(payload),
        "model": payload.get("model") or payload.get("model_id"),
        "status": "active",
        "last_activity_at": now_iso(),
    })
    internal_id = session.get("id")
    if not isinstance(internal_id, str):
        raise RuntimeError("ACC não retornou o identificador interno da sessão.")
    state.setdefault("sessions", {})[external_id] = internal_id
    write_state(state)
    return agent_id, internal_id


def emit_event(agent_id: str, session_id: str, event_type: str, title: str,
               payload: dict[str, Any]) -> None:
    request("POST", "/api/v1/events", {
        "agent_id": agent_id,
        "agent_name": AGENT_NAME,
        "session_id": session_id,
        "event_type": event_type,
        "severity": "warning" if event_type == "tool.failed" else "info",
        "title": title[:180],
        "payload": payload,
    })


def handle(payload: dict[str, Any]) -> None:
    event = payload.get("hook_event_name", "")
    state = read_state()
    agent_id, session_id = ensure_session(payload, state)
    external_id = payload.get("conversation_id") or payload.get("session_id")

    if event == "sessionStart":
        emit_event(agent_id, session_id, "session.started", "Sessão do Cursor iniciada", {
            "composer_mode": str(payload.get("composer_mode") or "")[:40],
            "is_background_agent": payload.get("is_background_agent") if isinstance(payload.get("is_background_agent"), bool) else None,
            "source": "cursor-hook",
        })

    elif event in {"postToolUse", "postToolUseFailure"}:
        tool_name = payload.get("tool_name")
        if isinstance(tool_name, str):
            event_type = "tool.failed" if event == "postToolUseFailure" else "tool.completed"
            safe_payload = {
                "tool_name": tool_name[:80],
                "duration_ms": payload.get("duration") if isinstance(payload.get("duration"), (int, float)) else None,
                "failure_type": str(payload.get("failure_type") or "")[:40] if event == "postToolUseFailure" else None,
                "model": (payload.get("model") or payload.get("model_id") or "")[:120],
                "source": "cursor-hook",
            }
            emit_event(agent_id, session_id, event_type, f"Cursor: {tool_name[:80]}", safe_payload)

    elif event == "sessionEnd":
        reason = payload.get("reason", "user_close")
        status = "completed" if reason == "completed" else "unknown"
        request("POST", "/api/v1/sessions", {
            "provider": PROVIDER,
            "external_session_id": external_id,
            "agent_id": agent_id,
            "agent_name": AGENT_NAME,
            "status": status,
            "ended_at": now_iso(),
            "last_activity_at": now_iso(),
        })
        emit_event(agent_id, session_id, "session.ended", "Sessão do Cursor encerrada", {
            "reason": str(reason)[:40],
            "duration_ms": payload.get("duration_ms") if isinstance(payload.get("duration_ms"), (int, float)) else None,
            "is_background_agent": payload.get("is_background_agent") if isinstance(payload.get("is_background_agent"), bool) else None,
            "source": "cursor-hook",
        })

    elif event == "stop":
        status = payload.get("status")
        if status in {"completed", "aborted", "error"}:
            request("POST", "/api/v1/sessions", {
                "provider": PROVIDER,
                "external_session_id": external_id,
                "agent_id": agent_id,
                "agent_name": AGENT_NAME,
                "status": "idle",
                "last_activity_at": now_iso(),
            })


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("Payload do hook precisa ser um objeto JSON.")
        handle(payload)
        # Hook responses must be valid JSON. These hooks are observational.
        sys.stdout.write("{}\n")
        return 0
    except (OSError, ValueError, RuntimeError, urllib.error.URLError, json.JSONDecodeError) as exc:
        # Fail open: telemetry outages must never block the user's coding session.
        sys.stderr.write(f"[ACC Cursor hook] {exc}\n")
        sys.stdout.write("{}\n")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
