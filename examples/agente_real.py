import time
from acc_client import ACCClient


def executar_pipeline():
    acc = ACCClient(
        agent_id="sales-outreach-01",
        agent_name="Agente Prospecção B2B",
    )

    # 1. Registra início da tarefa (agente fica ONLINE no painel)
    print("[1/3] Iniciando pipeline de prospecção...")
    acc.send_event(
        event_type="task.started",
        title="Coletando e qualificando leads B2B",
        payload={"fonte": "CRM Local", "limite": 12},
    )
    time.sleep(2)

    # 2. Prepara a ação crítica e solicita autorização humana
    lote = {
        "destinatarios": 12,
        "campanha": "Q4-Outreach-Direto",
        "custo_estimado_usd": 0.48,
    }
    print("[2/3] Ação crítica pronta. Aguardando decisão no celular...")

    aprovado = acc.request_approval(
        title="Disparar 12 e-mails comerciais qualificados",
        description="Leads validados sem duplicidade. Confirme para iniciar o envio.",
        payload=lote,
    )

    # 3. Executa ou aborta conforme sua decisão no painel
    if aprovado:
        print("[3/3] APROVADO! Executando envio dos e-mails...")
        time.sleep(2)
        acc.send_event(
            event_type="task.completed",
            title="Lote de 12 e-mails enviado com sucesso",
            payload={"enviados": 12, "falhas": 0},
        )
        print("Concluído com sucesso.")
    else:
        print("[3/3] REJEITADO pelo operador. Disparo cancelado com segurança.")
        acc.send_event(
            event_type="error.raised",
            severity="warning",
            title="Disparo cancelado após rejeição humana",
            payload=lote,
        )


if __name__ == "__main__":
    executar_pipeline()