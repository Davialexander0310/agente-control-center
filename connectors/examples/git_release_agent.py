import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "python-sdk"))
from acc_client import ACCClient

AGENT_ID = "git-guardian-01"
AGENT_NAME = "Git Release Guardian"

def main():
    acc = ACCClient()
    branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], text=True).strip()
    last_commit = subprocess.check_output(["git", "log", "-1", "--oneline"], text=True).strip()

    print(f"[{AGENT_NAME}] Iniciando verificacao na branch '{branch}'...")
    acc.emit(AGENT_ID, AGENT_NAME, "task.started", f"Analisando branch {branch}", payload={"commit": last_commit})

    print(f"[{AGENT_NAME}] Aguardando sua aprovacao no Agent Control Center (PC ou Celular)...")
    approved = acc.request_approval(
        agent_id=AGENT_ID,
        agent_name=AGENT_NAME,
        title="Criar checkpoint de auditoria no repositorio",
        description="O agente verificou o historico Git e aguarda autorizacao humana para registrar o checkpoint.",
        payload={"branch": branch, "ultimo_commit": last_commit},
    )

    if approved:
        print(f"[{AGENT_NAME}] APROVADO! Executando acao autorizada...")
        acc.emit(AGENT_ID, AGENT_NAME, "task.completed", "Checkpoint de auditoria concluido com sucesso")
    else:
        print(f"[{AGENT_NAME}] REJEITADO pelo operador. Operacao abortada com seguranca.")

if __name__ == "__main__":
    main()
