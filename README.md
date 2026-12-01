# Agent Control Center (ACC)

Central física e digital de supervisão, telemetria em tempo real e aprovação *Human-in-the-Loop* para múltiplos agentes de IA.

## Arquitetura
- **Core API (`apps/api`):** FastAPI + SQLite (SQLAlchemy) + WebSockets (`/ws`) + Autenticação via `X-API-Key`.
- **Mission Control UI (`apps/web`):** Interface PWA leve e responsiva (otimizada para telas 21:9 e desktops) com atualização em tempo real e feedback tátil.
- **Python SDK & Agentes (`connectors/`):** Cliente zero-dependências para emissão de eventos e bloqueio síncrono/assíncrono aguardando decisão humana.

## Como Executar
```bash
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
Acesse http://localhost:8000 (ou http://<IP-LOCAL>:8000 no dispositivo móvel) e execute um agente de exemplo:

Bash
python connectors/examples/git_release_agent.py
