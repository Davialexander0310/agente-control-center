# Agent Control Center (ACC)

Central física e digital de supervisão, telemetria em tempo real e aprovação **Human-in-the-Loop** para múltiplos agentes de IA, automações (n8n, OpenClaw) e scripts locais.

---

## Visão Geral da Arquitetura

O sistema segue o padrão de **Monólito Modular** leve, projetado para rodar localmente com baixo consumo de memória e baixa latência em rede local:

+-----------------------+       HTTP POST + X-API-Key       +--------------------------+
| Agentes / n8n / CLI   | --------------------------------> | Core API (FastAPI)       |
| (Python SDK / Webhook)| <-------------------------------- | SQLite + Fila Aprovação  |
+-----------------------+       Polling / Decisão           +--------------------------+
|
WebSocket (/ws)
v
+--------------------------+
| Mission Control PWA      |
| (Desktop & Tela 21:9)    |
+--------------------------+


- **Core API (`apps/api`):** FastAPI, SQLAlchemy (SQLite), WebSockets (`/ws`) para push em tempo real e autenticação por header `X-API-Key`.
- **Mission Control UI (`apps/web`):** Interface PWA instalável em modo *standalone*, adaptada tanto para monitores desktop quanto para dispositivos móveis em formato 21:9, com feedback tátil.
- **Connectors & SDK (`connectors/`):** Cliente Python zero-dependências (`ACCClient`) que bloqueia a execução de tarefas sensíveis até receber o aval humano.

---

## Como Executar

### 1. Iniciar o Servidor Core
```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
2. Acessar a Central de Controle
No PC: http://localhost:8000 (Documentação interativa da API em http://localhost:8000/docs)

No Celular (via Wi-Fi local): http://<IP-LOCAL-DO-PC>:8000 (use Adicionar à tela inicial no Chrome para instalar como app em tela cheia)

3. Executar o Agente de Exemplo
Em outro terminal na raiz do projeto:

PowerShell
python connectors/examples/git_release_agent.py
Integração com Webhooks / n8n
Qualquer serviço externo pode enviar eventos ou solicitar aprovação humana fazendo um POST para /api/v1/events:

Bash
curl -X POST http://localhost:8000/api/v1/events \
  -H "Content-Type: application/json" \
  -H "X-API-Key: acc-secret-key-2026" \
  -d '{
    "agent_id": "n8n-workflow-01",
    "agent_name": "Agente Comercial",
    "event_type": "approval.required",
    "severity": "high",
    "title": "Autorizar disparo de proposta",
    "description": "Cliente validado no CRM. Aguardando envio.",
    "payload": { "cliente": "Empresa X", "valor": 4500 }
  }'
Tipos de Evento Suportados (event_type)
task.started — Início de execução de tarefa

task.completed — Conclusão bem-sucedida

approval.required — Pausa o fluxo e cria card de decisão na UI

error.raised — Alerta de falha ou exceção

agent.heartbeat — Sinal de disponibilidade do agente
