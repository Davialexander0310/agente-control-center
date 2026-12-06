"""ACC Windows Executor connectivity process.

This first version only announces presence to ACC. It does not execute
commands, control applications, or collect machine telemetry.
"""
import logging
import os
import sys
import threading
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SDK_PATH = REPO_ROOT / "connectors" / "python-sdk"
sys.path.insert(0, str(SDK_PATH))

from acc_client import ACCClient  # noqa: E402


AGENT_ID = os.getenv("ACC_AGENT_ID", "pc-executor-01")
AGENT_NAME = os.getenv("ACC_AGENT_NAME", "ACC Windows Executor")
BASE_URL = os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000")
HEARTBEAT_INTERVAL = float(os.getenv("ACC_HEARTBEAT_INTERVAL", "30"))


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    try:
        client = ACCClient(base_url=BASE_URL)
        # Fail fast if the Core is unavailable or the API key is invalid.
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
        "Heartbeat ativo a cada %.0f segundos. Pressione Ctrl+C para encerrar.",
        HEARTBEAT_INTERVAL,
    )

    stop_event = threading.Event()
    try:
        while not stop_event.wait(1):
            pass
    except KeyboardInterrupt:
        logging.info("Encerrando conexão do Executor...")
    finally:
        client.stop_heartbeat(AGENT_ID)

    logging.info("Executor desconectado. O ACC o marcará como offline após 180s.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
