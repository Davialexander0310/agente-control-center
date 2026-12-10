"""Minimal integration pattern for an existing Python AI agent.

Set ACC_API_KEY and ACC_API_BASE_URL in the environment before running.
Replace run_agent_work() with your agent's actual inference/tool workflow.
"""
import os
import time
from uuid import uuid4

from acc_client import ACCClient

AGENT_ID = os.getenv("ACC_AGENT_ID", "my-ai-agent-01")
AGENT_NAME = os.getenv("ACC_AGENT_NAME", "My Python AI Agent")
ACC_URL = os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000")
SESSION_ID = os.getenv("ACC_SESSION_ID", str(uuid4()))
PROJECT_NAME = os.getenv("ACC_PROJECT_NAME")


def run_agent_work() -> str:
    """Replace this placeholder with the real agent's own task."""
    # Example: call your LLM, run your agent loop, and return a short summary.
    time.sleep(1)
    return "Replace this example with the real agent workflow."


def main() -> int:
    acc = ACCClient(base_url=ACC_URL, api_key=os.getenv("ACC_API_KEY"))
    acc.heartbeat(AGENT_ID, AGENT_NAME)
    acc.start_heartbeat(AGENT_ID, AGENT_NAME, interval=30)
    session = acc.report_session(
        provider="python-sdk-example",
        external_session_id=SESSION_ID,
        agent_id=AGENT_ID,
        agent_name=AGENT_NAME,
        status="active",
        project_name=PROJECT_NAME,
    )

    try:
        acc.emit(
            agent_id=AGENT_ID,
            agent_name=AGENT_NAME,
            event_type="task.started",
            title="Agente iniciou uma execução",
            severity="info",
            session_id=session["id"],
        )
        result = run_agent_work()
        acc.emit(
            agent_id=AGENT_ID,
            agent_name=AGENT_NAME,
            event_type="task.completed",
            title="Agente concluiu a execução",
            severity="info",
            description=result[:500],
            session_id=session["id"],
        )
        acc.report_session(
            provider="python-sdk-example",
            external_session_id=SESSION_ID,
            agent_id=AGENT_ID,
            agent_name=AGENT_NAME,
            status="completed",
            project_name=PROJECT_NAME,
        )
        print("ACC recebeu os eventos e a sessão do agente. Resultado:", result)
        return 0
    except Exception as exc:
        acc.emit(
            agent_id=AGENT_ID,
            agent_name=AGENT_NAME,
            event_type="error.raised",
            title="Agente falhou durante a execução",
            severity="high",
            description=str(exc)[:500],
            session_id=session["id"],
        )
        acc.report_session(
            provider="python-sdk-example",
            external_session_id=SESSION_ID,
            agent_id=AGENT_ID,
            agent_name=AGENT_NAME,
            status="unknown",
            project_name=PROJECT_NAME,
        )
        raise
    finally:
        acc.stop_heartbeat(AGENT_ID)


if __name__ == "__main__":
    raise SystemExit(main())
