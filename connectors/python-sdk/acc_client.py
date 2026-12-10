import json
import logging
import os
import threading
import time
import urllib.request
from typing import Any


logger = logging.getLogger(__name__)


class ACCClient:
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = (api_key or os.getenv("ACC_API_KEY", "")).strip()
        if not self.api_key:
            raise ValueError("Informe api_key ou configure ACC_API_KEY no ambiente.")
        self._heartbeat_threads: dict[str, tuple[threading.Event, threading.Thread]] = {}

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key,
        }
        data = json.dumps(body).encode("utf-8") if body else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def emit(
        self,
        agent_id: str,
        agent_name: str,
        event_type: str,
        title: str,
        severity: str = "info",
        description: str | None = None,
        payload: dict[str, Any] | None = None,
        session_id: str | None = None,
    ) -> dict:
        body = {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "event_type": event_type,
            "severity": severity,
            "title": title,
            "description": description,
            "payload": payload or {},
        }
        if session_id is not None:
            body["session_id"] = session_id
        return self._request("POST", "/api/v1/events", body)

    def heartbeat(
        self,
        agent_id: str,
        agent_name: str,
        capabilities: list[str] | None = None,
    ) -> dict:
        """Send presence and optional dynamically discovered capabilities to ACC."""
        body = {"agent_id": agent_id, "agent_name": agent_name}
        if capabilities is not None:
            body["capabilities"] = capabilities[:40]
        return self._request("POST", "/api/v1/agents/heartbeat", body)

    def report_session(
        self,
        provider: str,
        external_session_id: str,
        agent_id: str,
        agent_name: str,
        status: str = "unknown",
        display_name: str | None = None,
        project_name: str | None = None,
        model: str | None = None,
        started_at: str | None = None,
        last_activity_at: str | None = None,
        ended_at: str | None = None,
        usage: dict[str, int | None] | None = None,
    ) -> dict:
        """Create or update a provider-neutral agent session in ACC."""
        body: dict[str, Any] = {
            "provider": provider,
            "external_session_id": external_session_id,
            "agent_id": agent_id,
            "agent_name": agent_name,
            "status": status,
        }
        optional_fields = {
            "display_name": display_name,
            "project_name": project_name,
            "model": model,
            "started_at": started_at,
            "last_activity_at": last_activity_at,
            "ended_at": ended_at,
            "usage": usage,
        }
        body.update({key: value for key, value in optional_fields.items() if value is not None})
        return self._request("POST", "/api/v1/sessions", body)

    def start_heartbeat(
        self,
        agent_id: str,
        agent_name: str,
        interval: float = 30.0,
        capabilities: list[str] | None = None,
    ) -> None:
        """Send heartbeats in the background until stop_heartbeat is called."""
        if interval < 5:
            raise ValueError("O intervalo mínimo do heartbeat é de 5 segundos.")
        if agent_id in self._heartbeat_threads:
            stop_event, thread = self._heartbeat_threads[agent_id]
            if thread.is_alive():
                return
            self._heartbeat_threads.pop(agent_id, None)

        stop_event = threading.Event()

        def run() -> None:
            while not stop_event.is_set():
                try:
                    self.heartbeat(agent_id, agent_name, capabilities=capabilities)
                except Exception:
                    logger.exception("Falha ao enviar heartbeat do agente %s", agent_id)
                if stop_event.wait(interval):
                    break
            self._heartbeat_threads.pop(agent_id, None)

        thread = threading.Thread(
            target=run,
            name=f"acc-heartbeat-{agent_id}",
            daemon=True,
        )
        self._heartbeat_threads[agent_id] = (stop_event, thread)
        thread.start()

    def stop_heartbeat(self, agent_id: str) -> bool:
        """Stop the background heartbeat for an agent. Returns whether it existed."""
        heartbeat = self._heartbeat_threads.get(agent_id)
        if not heartbeat:
            return False
        stop_event, thread = heartbeat
        stop_event.set()
        if thread is not threading.current_thread():
            thread.join(timeout=2)
        self._heartbeat_threads.pop(agent_id, None)
        return True

    def create_task(self, action: str, requested_by: str = "ACC") -> dict:
        """Create a task that must be approved in the ACC before execution."""
        return self._request(
            "POST",
            "/api/v1/tasks",
            {"action": action, "requested_by": requested_by},
        )

    def claim_next_task(self, agent_id: str) -> dict:
        """Claim the next approved task assigned to this agent."""
        return self._request("GET", f"/api/v1/tasks/next/{agent_id}")

    def submit_task_result(
        self,
        task_id: str,
        agent_id: str,
        status: str,
        output: str = "",
        error: str | None = None,
    ) -> dict:
        """Send an execution result back to the ACC."""
        return self._request(
            "POST",
            f"/api/v1/tasks/{task_id}/result",
            {
                "agent_id": agent_id,
                "status": status,
                "output": output,
                "error": error,
            },
        )

    def request_approval(
        self,
        agent_id: str,
        agent_name: str,
        title: str,
        description: str | None = None,
        payload: dict[str, Any] | None = None,
        poll_interval: float = 1.5,
        timeout: float = 300.0,
    ) -> bool:
        res = self.emit(
            agent_id=agent_id,
            agent_name=agent_name,
            event_type="approval.required",
            severity="high",
            title=title,
            description=description,
            payload=payload,
        )
        approval_id = res["approval_id"]
        deadline = time.time() + timeout
        while time.time() < deadline:
            status_data = self._request("GET", f"/api/v1/approvals/{approval_id}")
            if status_data["status"] == "approved":
                return True
            if status_data["status"] == "rejected":
                return False
            time.sleep(poll_interval)
        raise TimeoutError("Tempo limite de aprovacao humana excedido.")
