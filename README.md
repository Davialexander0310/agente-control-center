# Agent Control Center (ACC)

[![CI - API Tests](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml/badge.svg)](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket%20%2B%20REST-009688)

Central de governanca **Human-in-the-Loop** em tempo real para agentes autonomos e automacoes locais. Permite acompanhar telemetria em um painel PWA mobile-first e pausar acoes criticas ate receber aprovacao explicita do operador.

## Arquitetura

```mermaid
flowchart LR
    A[Agente Python / n8n] -->|POST /api/v1/events + X-API-Key| B[FastAPI Backend]
    B --> C[(SQLite)]
    B -->|WebSocket Broadcast| D[Painel PWA Mobile / Desktop]
    D -->|APROVAR / REJEITAR| B
    A -->|Polling GET /approvals/id| B
```

## Principais Recursos

- **Governanca Human-in-the-Loop:** Agentes entram automaticamente em estado `blocked` ao emitir `approval.required` e aguardam decisao humana antes de prosseguir.
- **Telemetria em Tempo Real:** Atualizacao instantanea de status dos agentes, feed de eventos e fila de pendencias via WebSocket.
- **PWA Mobile-First com Tela Sempre Ativa:** Interface otimizada para smartphones na rede local com Screen Wake Lock API e fallback via Canvas em HTTP.
- **Seguranca por Design:** Autenticacao via `X-API-Key` validada em tempo constante (`secrets.compare_digest`), com segredos isolados em `.env`.
- **SDK Leve (`acc_client.py`):** Cliente Python sem dependencias externas (`urllib`) pronto para plugar em qualquer script.

## Como Executar

1. Configure sua chave de API: `copy .env.example apps\api\.env`
2. Inicie o servidor com um comando: `.\start.ps1`
3. Teste o fluxo completo em outro terminal: `python examples\agente_real.py`

## Testes Automatizados

```powershell
cd apps\api
python -m pytest -v
```
