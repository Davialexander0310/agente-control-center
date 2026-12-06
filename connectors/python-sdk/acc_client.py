import json
import os
import time
import urllib.request
from typing import Any

class ACCClient:
    def __init__(self, base_url: str = "http://localhost:8000", api_key: str | None = None):
        self.base_url = base_url.rstrip("/")
        self.api_key = (api_key or os.getenv("ACC_API_KEY", "")).strip()
        if not self.api_key:
            raise ValueError("Informe api_key ou configure ACC_API_KEY no ambiente.")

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
    ) -> dict:
        return self._request(
            "POST",
            "/api/v1/events",
            {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "event_type": event_type,
                "severity": severity,
                "title": title,
                "description": description,
                "payload": payload or {},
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
