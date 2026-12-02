import time
from acc_client import ACCClient

pesquisa = ACCClient("research-01", "Agente Pesquisa")
crm = ACCClient("crm-01", "Agente CRM")
financeiro = ACCClient("fin-01", "Agente Financeiro")

print("--- Iniciando ecossistema autonomo ---")
pesquisa.request_approval("Coletar metricas internas de desempenho", severity="info")
time.sleep(1.5)

crm.request_approval("Atualizar tags de leads qualificados no cache", severity="info")
time.sleep(1.5)

pesquisa.request_approval("Gerar rascunho de relatorio semanal", severity="info")
time.sleep(1.5)

aprovado = financeiro.request_approval(
    title="Executar pagamento PIX de R$ 4.850,00 para fornecedor",
    description="Transferencia bancaria externa aguardando confirmacao do operador.",
    severity="high",
    payload={"valor": 4850.00, "destinatario": "Cloud Infra LTDA"},
)

if aprovado:
    financeiro.send_event("task.completed", "Pagamento PIX liquidado com sucesso")
    print(">>> Operacao autorizada e concluida!")
else:
    print(">>> Operacao bloqueada pelo operador.")
