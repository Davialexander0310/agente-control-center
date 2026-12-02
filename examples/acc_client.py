import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path


def _load_local_env() -> None:
    if os.getenv("ACC_API_KEY"):
        return
    here = Path(__file__).resolve()
    candidates = [
        Path.cwd() / ".env",
        Path.cwd() / "apps" / "api" / ".env",
        here.parents[1] / ".env",
        here.parents[1] / "apps" / "api" / ".env",
    ]
    for env_path in candidates:
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
            if os.getenv("ACC_API_KEY"):
                return


class ACCClient:
    def __init__(
        self,
        agent_id: str,
        agent_name: str,
        base_url: str = "http://127.0.0.1:8000",
        api_key: str | None = None,
    ):
        _load_local_env()
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key or os.getenv("ACC_API_KEY", "")
        if not self.api_key:
            raise ValueError("ACC_API_KEY não encontrada no ambiente nem em apps/api/.env")

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        url = f"{self.base_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Content-Type": "application/json",
                "X-API-Key": self.api_key,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Erro ACC ({exc.code}): {detail}") from exc

    def send_event(
        self,
        event_type: str,
        title: str,
        description: str | None = None,
        payload: dict | None = None,
        severity: str = "info",
    ) -> dict:
        return self._request(
            "POST",
            "/api/v1/events",
            {
                "agent_id": self.agent_id,
                "agent_name": self.agent_name,
                "event_type": event_type,
                "severity": severity,
                "title": title,
                "description": description,
                "payload": payload or {},
            },
        )

    def request_approval(
        self,
        title: str,
        description: str = "",
        payload: dict | None = None,
        severity: str = "high",
        poll_interval: float = 2.0,
        timeout: float = 300.0,
    ) -> bool:
        res = self.send_event(
            event_type="approval.required",
            title=title,
            description=description,
            payload=payload,
            severity=severity,
        )
        approval_id = res.get("approval_id")
        if not approval_id:
            raise RuntimeError("API não retornou approval_id")

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            status_data = self._request("GET", f"/api/v1/approvals/{approval_id}")
            status = status_data.get("status")
            if status == "approved":
                return True
            if status == "rejected":
                return False
            time.sleep(poll_interval)

        raise TimeoutError(f"Tempo esgotado aguardando aprovação ({timeout}s)")