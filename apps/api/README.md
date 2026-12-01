# Agent Control Center (ACC)

Central física e digital de supervisão, telemetria em tempo real e aprovação **Human-in-the-Loop** para múltiplos agentes de IA, automações (n8n, OpenClaw) e scripts locais.

---

## Visão Geral da Arquitetura

- [Core API] (`apps/api`): FastAPI + SQLIte (SQLAlchemy) + WebSockets (`/ws`) + Autenticação via `X-API-Key`.
- [Mission Control UI] (`apps/web`): Interface PWA leve e responsiva (otimizada para telas 21:9 e desktops) com atualização em tempo real e feedback tátil.
- [Connectors & SDK] (`connectors/`): Cliente Python zero-dependências (`ACCClient`) para emissão de eventos e bloqueio síncrono aguardando decisão humana.

---

## Como Executar

### 1. Iniciar o Servidor Core
```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Acessar a Central de Controle
- No PC: http://localhost:8000 (Documentação da API em http://localhost:8000/docs)
- No Celular (via Wi-Fi local): http://<IP-LOCAL-DO-PC>:8000

### 3. Executar o Agente de Exemplo
```powershell
python connectors/examples/git_release_agent.py
```

---

## Integração com Webhooks / n8n

Qualquer serviço externo pode enviar eventos ou solicitar aprovação humana fazendo um POST para `/api/v1/events` com o header `X-API-Key: acc-secret-key-2026`.

```json
{
  "agent_id": "n8n-workflow-01",
  "agent_name": "Agente Comercial",
  "event_type": "approval.required",
  "severity": "high",
  "title": "Autorizar disparo de proposta",
  "description": "Cliente validado no CRM. Aguardando envio.",
  "payload": { "cliente": "Empresa X", "valor": 4500 }
}
```

### Tipos de Evento Suportados (`event_type`)
- task.started - Início de execução de tarefa
- task.completed - Conclusão bem-sucedida
- approval.required - Pausa o fluxo e cria card de decisão na UI
- error.raised - Alerta de falha ou exceção
- agent.heartbeat - Sinal de disponibilidade do agente
