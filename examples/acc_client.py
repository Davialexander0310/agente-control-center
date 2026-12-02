import json
import os
import time
import urllib.request
from pathlib import Path


def _load_api_key() -> str:
    key = os.getenv("ACC_API_KEY", "").strip()
    if key:
        return key
    for env_path in (Path("apps/api/.env"), Path(".env")):
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("ACC_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("ACC_API_KEY nao encontrada.")


class ACCClient:
    def __init__(self, agent_id: str, agent_name: str, base_url: str = "http://127.0.0.1:8000"):
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.base_url = base_url.rstrip("/")
        self.api_key = _load_api_key()

    def _request(self, method: str, path: str, data: dict | None = None) -> dict:
        body = json.dumps(data).encode("utf-8") if data is not None else None
        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=body,
            method=method,
            headers={"Content-Type": "application/json", "X-API-Key": self.api_key},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def send_event(self, event_type: str, title: str, severity: str = "info", description: str | None = None, payload: dict | None = None) -> dict:
        return self._request("POST", "/api/v1/events", {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "event_type": event_type,
            "severity": severity,
            "title": title,
            "description": description,
            "payload": payload or {},
        })

    def request_approval(self, title: str, description: str | None = None, severity: str = "info", payload: dict | None = None, poll_interval: float = 1.5) -> bool:
        res = self.send_event("approval.required", title, severity=severity, description=description, payload=payload)
        if res.get("auto_approved"):
            print(f"[FILTRO AUTO-APROVOU] {self.agent_name}: {title}")
            return True

        approval_id = res["approval_id"]
        print(f"[JARVIS ESCALOU] {self.agent_name} aguardando decisao humana: {title}")
        while True:
            status_data = self._request("GET", f"/api/v1/approvals/{approval_id}")
            st = status_data["status"]
            if st in ("approved", "auto_approved"):
                return True
            if st == "rejected":
                return False
            time.sleep(poll_interval)
