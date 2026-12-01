```
# Agent Control Center (ACC)

Central física e digital de supervisão, telemetria em tempo real e aprovação **Human-in-the-Loop** para múltiplos agentes de IA.

## Arquitetura
- **Core API (`apps/api`):** FastAPI + SQLite + WebSockets (`/ws`) + Autenticação via `X-API-Key`.
- **Mission Control UI (`apps/web`):** Interface PWA responsiva (telas 21:9 e desktop) com atualização em tempo real.
- **Python SDK & Agentes (`connectors/`):** Cliente zero-dependências (`ACCClient`) que aguarda decisão humana.

## Como Executar

1. Inicie o servidor na pasta `apps/api`:
```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

```

2. Acesse `http://localhost:8000` (ou `http://<IP-LOCAL>:8000` no celular) e rode o agente de exemplo:

PowerShell

```
python connectors/examples/git_release_agent.py

```

## Integração via Webhook / n8n

Envie um `POST` para `/api/v1/events` com o header `X-API-Key: acc-secret-key-2026`:

JSON

```
{
  "agent_id": "n8n-workflow-01",
  "agent_name": "Agente Comercial",
  "event_type": "approval.required",
  "severity": "high",
  "title": "Autorizar disparo de proposta",
  "payload": { "cliente": "Empresa X", "valor": 4500 }
}
```
