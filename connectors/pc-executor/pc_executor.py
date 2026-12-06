"""ACC Windows Executor with a small, approval-gated action allowlist."""
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SDK_PATH = REPO_ROOT / "connectors" / "python-sdk"
API_APP_PATH = REPO_ROOT / "apps" / "api" / "app"
sys.path.insert(0, str(SDK_PATH))
sys.path.insert(0, str(API_APP_PATH))

from acc_client import ACCClient  # noqa: E402
from action_catalog import get_action_definition  # noqa: E402


AGENT_ID = os.getenv("ACC_AGENT_ID", "pc-executor-01")
AGENT_NAME = os.getenv("ACC_AGENT_NAME", "ACC Windows Executor")
BASE_URL = os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000")
HEARTBEAT_INTERVAL = float(os.getenv("ACC_HEARTBEAT_INTERVAL", "30"))
POLL_INTERVAL = float(os.getenv("ACC_TASK_POLL_INTERVAL", "2"))


def open_notepad() -> tuple[str, str]:
    """Open the fixed Windows Notepad executable without invoking a shell."""
    if os.name != "nt":
        raise RuntimeError("A ação abrir Bloco de Notas só é suportada no Windows.")
    subprocess.Popen(["notepad.exe"], close_fds=True)
    return "Bloco de Notas aberto com sucesso.", ""


ACTION_HANDLERS = {
    "open_notepad": open_notepad,
}


def execute_task(task: dict) -> tuple[str, str]:
    """Resolve a task through the catalog and a fixed local handler allowlist."""
    action_id = str(task.get("action", ""))
    definition = get_action_definition(action_id)
    if not definition or definition.get("enabled") is not True:
        raise ValueError(f"Ação não cadastrada ou indisponível: {action_id!r}")

    platform = "windows" if os.name == "nt" else "other"
    if platform not in definition.get("platforms", []):
        raise RuntimeError(f"A ação {action_id!r} não é suportada nesta plataforma.")

    handler = ACTION_HANDLERS.get(action_id)
    if handler is None:
        raise ValueError(f"Ação sem executor implementado: {action_id!r}")

    return handler()


def process_pending_tasks(client: ACCClient) -> None:
    response = client.claim_next_task(AGENT_ID)
    task = response.get("task")
    if not task:
        return

    task_id = task["id"]
    logging.info("Tarefa recebida: %s — %s", task_id, task.get("title", ""))

    try:
        output, _ = execute_task(task)
        client.submit_task_result(
            task_id=task_id,
            agent_id=AGENT_ID,
            status="completed",
            output=output,
        )
        logging.info("Tarefa concluída: %s", task_id)
    except Exception as exc:
        message = str(exc)[:2000]
        try:
            client.submit_task_result(
                task_id=task_id,
                agent_id=AGENT_ID,
                status="failed",
                output="",
                error=message,
            )
        except Exception:
            logging.exception("Não foi possível registrar a falha da tarefa %s", task_id)
        logging.exception("Falha ao executar tarefa %s", task_id)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    try:
        client = ACCClient(base_url=BASE_URL)
        result = client.heartbeat(AGENT_ID, AGENT_NAME)
        logging.info(
            "Conectado ao ACC Core: agente=%s recebido_em=%s",
            result.get("agent_id", AGENT_ID),
            result.get("received_at", "horário não informado"),
        )
    except Exception:
        logging.exception(
            "Não foi possível registrar o Executor no ACC. "
            "Confira o servidor, ACC_API_KEY e ACC_API_BASE_URL."
        )
        return 1

    client.start_heartbeat(
        agent_id=AGENT_ID,
        agent_name=AGENT_NAME,
        interval=HEARTBEAT_INTERVAL,
    )
    logging.info(
        "Executor ativo. Heartbeat: %.0fs | consulta de tarefas: %.0fs. Ctrl+C encerra.",
        HEARTBEAT_INTERVAL,
        POLL_INTERVAL,
    )

    try:
        while True:
            try:
                process_pending_tasks(client)
            except Exception:
                logging.exception("Falha ao consultar a fila de tarefas")
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        logging.info("Encerrando Executor...")
    finally:
        client.stop_heartbeat(AGENT_ID)

    logging.info("Executor desconectado. O ACC o marcará como offline após 180s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
