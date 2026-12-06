"""ACC Windows Executor with a small, approval-gated action allowlist."""
import csv
import io
import logging
import os
import platform
import subprocess
import sys
import time
import webbrowser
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


def _require_windows() -> None:
    if os.name != "nt":
        raise RuntimeError("Esta ação só é suportada no Windows.")


def open_notepad() -> tuple[str, str]:
    """Open the fixed Windows Notepad executable without invoking a shell."""
    _require_windows()
    subprocess.Popen(["notepad.exe"], close_fds=True)
    return "Bloco de Notas aberto com sucesso.", ""


def open_calculator() -> tuple[str, str]:
    """Open the fixed Windows Calculator executable without invoking a shell."""
    _require_windows()
    subprocess.Popen(["calc.exe"], close_fds=True)
    return "Calculadora aberta com sucesso.", ""


def open_browser() -> tuple[str, str]:
    """Open the default browser on a fixed, safe test page; no URL is accepted from the caller."""
    _require_windows()
    opened = webbrowser.open("https://example.com", new=2)
    if not opened:
        raise RuntimeError("Não foi possível abrir o navegador padrão.")
    return "Navegador padrão aberto na página de teste example.com.", ""


def get_system_info() -> tuple[str, str]:
    """Return a small, non-identifying set of local system details."""
    _require_windows()
    details = [
        f"Sistema: {platform.system()}",
        f"Versão: {platform.version()}",
        f"Edição: {platform.release()}",
        f"Arquitetura: {platform.machine()}",
        f"Python: {platform.python_version()}",
    ]
    return "\n".join(details), ""


def get_running_processes() -> tuple[str, str]:
    """Return process names and PIDs only; never expose command lines or paths."""
    _require_windows()
    result = subprocess.run(
        ["tasklist", "/FO", "CSV", "/NH"],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    rows = list(csv.reader(io.StringIO(result.stdout)))
    processes = [
        f"{row[0]} (PID {row[1]})"
        for row in rows
        if len(row) >= 2 and row[0] and row[1].isdigit()
    ]
    if not processes:
        return "Nenhum processo foi retornado pelo Windows.", ""
    visible = processes[:20]
    suffix = f"\n... e mais {len(processes) - 20} processo(s)." if len(processes) > 20 else ""
    return f"Processos encontrados: {len(processes)}\n" + "\n".join(visible) + suffix, ""


def get_resource_usage() -> tuple[str, str]:
    """Return CPU load and physical memory totals from fixed PowerShell CIM queries."""
    _require_windows()
    command = (
        "$cpu = Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average; "
        "$os = Get-CimInstance Win32_OperatingSystem; "
        "[PSCustomObject]@{ CpuPercent = [math]::Round($cpu.Average, 1); "
        "MemoryTotalMB = [math]::Round($os.TotalVisibleMemorySize / 1024, 0); "
        "MemoryFreeMB = [math]::Round($os.FreePhysicalMemory / 1024, 0) } | ConvertTo-Json -Compress"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        check=True, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=20,
    )
    import json
    data = json.loads(result.stdout)
    total = int(data["MemoryTotalMB"])
    free = int(data["MemoryFreeMB"])
    used = max(total - free, 0)
    percent = round((used / total) * 100, 1) if total else 0
    return (
        f"Uso médio de CPU: {data['CpuPercent']}%\\n"
        f"RAM usada: {used} MB de {total} MB ({percent}%)\\n"
        f"RAM livre: {free} MB",
        "",
    )


def capture_screen() -> tuple[str, str]:
    """Capture the primary display to a local PNG; image bytes are never sent to ACC."""
    _require_windows()
    from datetime import datetime
    capture_dir = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "ACC" / "captures"
    capture_dir.mkdir(parents=True, exist_ok=True)
    filename = f"screen-{datetime.now().strftime('%Y%m%d-%H%M%S')}.png"
    output_path = capture_dir / filename
    escaped_path = str(output_path).replace("'", "''")
    command = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "$bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bitmap = New-Object System.Drawing.Bitmap($bounds.Width, $bounds.Height); "
        "$graphics = [System.Drawing.Graphics]::FromImage($bitmap); "
        "$graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size); "
        f"$bitmap.Save('{escaped_path}', [System.Drawing.Imaging.ImageFormat]::Png); "
        "$graphics.Dispose(); $bitmap.Dispose()"
    )
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
        check=True, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=30,
    )
    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("O Windows não gerou o arquivo de captura.")
    return (
        f"Captura da tela principal salva localmente: {output_path}\\n"
        "A imagem não foi enviada ao ACC Core.",
        "",
    )


ACTION_HANDLERS = {
    "open_notepad": open_notepad,
    "open_calculator": open_calculator,
    "open_browser": open_browser,
    "get_system_info": get_system_info,
    "get_running_processes": get_running_processes,
    "get_resource_usage": get_resource_usage,
    "capture_screen": capture_screen,
}


def execute_task(task: dict) -> tuple[str, str]:
    """Resolve a task through the catalog and a fixed local handler allowlist."""
    action_id = str(task.get("action", ""))
    definition = get_action_definition(action_id)
    if not definition or definition.get("enabled") is not True:
        raise ValueError(f"Ação não cadastrada ou indisponível: {action_id!r}")

    platform_name = "windows" if os.name == "nt" else "other"
    if platform_name not in definition.get("platforms", []):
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
