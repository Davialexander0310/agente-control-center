"""Universal MCP bridge between MCP-compatible AI hosts and the ACC Core.

This process is launched by the AI host over stdio. It uses the existing ACC
API key locally and exposes a provider-neutral set of tools through MCP.
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any, Literal

ROOT = Path(__file__).resolve().parents[2]
SDK_PATH = ROOT / "connectors" / "python-sdk"
sys.path.insert(0, str(SDK_PATH))

from acc_client import ACCClient  # noqa: E402
from mcp.server.mcpserver import MCPServer  # noqa: E402

logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger("acc.mcp")

ACC_URL = os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000")
ACC_KEY = os.getenv("ACC_API_KEY", "").strip()
if not ACC_KEY:
    raise RuntimeError(
        "ACC_API_KEY não encontrada. Inicie o gateway pelo start.ps1 "
        "para carregar a chave local de apps/api/.env."
    )

client = ACCClient(base_url=ACC_URL, api_key=ACC_KEY)
mcp = MCPServer(
    "Agent Control Center",
    instructions=(
        "Você está conectado ao Agent Control Center (ACC). "
        "Registre sua identidade com acc_register_agent antes de reportar atividade. "
        "Quando o host fornecer um ID de sessão estável, use acc_report_session para atualizar a sessão; "
        "não invente tokens nem metadados indisponíveis. "
        "Use acc_request_computer_action para solicitar ações locais; toda ação "
        "precisa de aprovação humana no painel. Nunca tente contornar aprovações."
    ),
    version="0.1.0",
)

_registered: dict[str, str] = {}


@mcp.tool()
def acc_register_agent(
    agent_id: str,
    agent_name: str,
    capabilities: list[str] | None = None,
) -> dict[str, Any]:
    """Register this AI agent in ACC and keep its presence online while this MCP connection runs."""
    agent_id = agent_id.strip()
    agent_name = agent_name.strip()
    if not agent_id or not agent_name:
        raise ValueError("agent_id e agent_name são obrigatórios.")
    if len(agent_id) > 128 or len(agent_name) > 200:
        raise ValueError("Identificador ou nome excede o limite permitido.")

    capability_names = [
        item.strip()[:80]
        for item in (capabilities or [])
        if isinstance(item, str) and item.strip()
    ][:40]
    client.heartbeat(agent_id, agent_name, capabilities=capability_names)
    client.start_heartbeat(
        agent_id,
        agent_name,
        interval=30,
        capabilities=capability_names,
    )
    client.emit(
        agent_id=agent_id,
        agent_name=agent_name,
        event_type="agent.heartbeat",
        title="Agente conectado pelo gateway MCP",
        severity="info",
        payload={
            "integration": "MCP",
            "capabilities": capability_names,
        },
    )
    _registered[agent_id] = agent_name
    return {
        "registered": True,
        "agent_id": agent_id,
        "agent_name": agent_name,
        "integration": "MCP",
        "heartbeat_interval_seconds": 30,
    }


@mcp.tool()
def acc_report_session(
    agent_id: str,
    provider: str,
    external_session_id: str,
    status: Literal["active", "idle", "completed", "unknown"] = "unknown",
    display_name: str | None = None,
    project_name: str | None = None,
    model: str | None = None,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    cache_read_tokens: int | None = None,
    cache_write_tokens: int | None = None,
) -> dict[str, Any]:
    """Create or update a session when the host exposes a stable session ID and these metadata."""
    agent_name = _registered.get(agent_id)
    if not agent_name:
        raise ValueError("Registre o agente primeiro com acc_register_agent.")
    usage_values = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read_tokens,
        "cache_write_tokens": cache_write_tokens,
    }
    usage = {key: value for key, value in usage_values.items() if value is not None}
    return client.report_session(
        provider=provider,
        external_session_id=external_session_id,
        agent_id=agent_id,
        agent_name=agent_name,
        status=status,
        display_name=display_name,
        project_name=project_name,
        model=model,
        usage=usage or None,
    )


@mcp.tool()
def acc_report_event(
    agent_id: str,
    event_type: Literal["task.started", "task.completed", "error.raised"],
    title: str,
    severity: Literal["info", "warning", "high", "critical"] = "info",
    description: str | None = None,
    payload: dict[str, Any] | None = None,
    session_id: str | None = None,
) -> dict[str, Any]:
    """Send a task event to the ACC timeline and optionally link it to a reported session."""
    agent_name = _registered.get(agent_id)
    if not agent_name:
        raise ValueError("Registre o agente primeiro com acc_register_agent.")
    return client.emit(
        agent_id=agent_id,
        agent_name=agent_name,
        event_type=event_type,
        title=title,
        severity=severity,
        description=description,
        payload=payload or {},
        session_id=session_id,
    )


@mcp.tool()
def acc_request_human_approval(
    agent_id: str,
    title: str,
    description: str,
    timeout_seconds: int = 300,
) -> dict[str, Any]:
    """Pause the agent workflow until a human approves or rejects the request in ACC."""
    agent_name = _registered.get(agent_id)
    if not agent_name:
        raise ValueError("Registre o agente primeiro com acc_register_agent.")
    if timeout_seconds < 10 or timeout_seconds > 1800:
        raise ValueError("timeout_seconds deve ficar entre 10 e 1800.")
    approved = client.request_approval(
        agent_id=agent_id,
        agent_name=agent_name,
        title=title,
        description=description,
        payload={"integration": "MCP", "requested_by": agent_id},
        timeout=float(timeout_seconds),
    )
    return {"approved": approved, "agent_id": agent_id}


@mcp.tool()
def acc_list_agents() -> list[dict[str, Any]]:
    """List agents currently known to the ACC and their heartbeat-based presence."""
    return client._request("GET", "/api/v1/agents")


@mcp.tool()
def acc_list_computer_actions() -> list[dict[str, Any]]:
    """Discover the fixed, allowlisted Windows actions available through the ACC Executor."""
    return client._request("GET", "/api/v1/tasks/actions")


@mcp.tool()
def acc_request_computer_action(
    action_id: str,
    reason: str,
    agent_id: str,
) -> dict[str, Any]:
    """Request a local Windows action. The ACC operator must approve it before execution."""
    if agent_id not in _registered:
        raise ValueError("Registre o agente primeiro com acc_register_agent.")
    if not reason.strip():
        raise ValueError("Explique o motivo da solicitação.")
    result = client.create_task(
        action=action_id,
        requested_by=f"MCP:{agent_id[:40]} | {reason.strip()[:70]}",
    )
    return {
        "task": result,
        "message": "Ação enviada para aprovação humana. Ela ainda não foi executada.",
        "reason": reason[:1000],
    }


def main() -> None:
    logger.info("ACC MCP gateway starting; Core=%s", ACC_URL)
    try:
        mcp.run(transport="stdio")
    finally:
        for agent_id in list(_registered):
            client.stop_heartbeat(agent_id)
        logger.info("ACC MCP gateway stopped")


if __name__ == "__main__":
    main()
