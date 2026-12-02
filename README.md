# Agent Control Center (ACC) — Jarvis Governance Core

[![CI - API Tests](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml/badge.svg)]([https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml))
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket%20%2B%20REST-009688)

Camada de governanca **Human-in-the-Loop** e supervisao por voz para ecossistemas de agentes autonomos. Enquanto rotinas seguras sao auto-aprovadas silenciosamente pelo motor de politicas, acoes criticas ou falhas acionam um painel OLED minimalista com matriz de LEDs animada e comandos de voz estilo Jarvis.

## Arquitetura

```mermaid
flowchart LR
    A[Ecossistema de Agentes] -->|POST /api/v1/events + X-API-Key| B[Motor de Politicas]
    B -->|Rotina Segura| C[Auto-Aprovacao Silenciosa]
    B -->|Alto Risco / Erro| D[WebSocket Broadcast]
    D --> E[Companion Mobile Matriz LED 48x24 + Voz]
    E -->|Toque ou Voz: Aprovar / Rejeitar| B
```

## Principais Recursos

- **Filtro Autonomo de Risco (policies.json + policy.py):** Avalia palavras-chave sensiveis (pix, deploy, deletar, e-mail), limites financeiros (max_auto_approve_brl) e severidade. Rotinas seguras seguem sem interrupcao.
- **Interface Preto OLED + Matriz LED 48x24:** Renderizada em Canvas com animacoes vivas (piscadas, olhar curioso, arcos verdes de auto-aprovacao, alerta ambar e X vermelho em falhas).
- **Modo Jarvis (TTS & STT):** Alertas falados em portugues e resposta por voz ao tocar na matriz (aprovar, rejeitar, resolver, status).
- **SDK Leve (examples/acc_client.py):** Integracao imediata via decorator @governanca_jarvis ou request_approval() sem dependencias externas.

## Como Executar

1. Configure a chave de acesso: copy .env.example apps\api\.env
2. Inicie o servidor: .\start.ps1
3. Rode a simulacao do ecossistema: python examples\ecossistema_agentes.py

> **Dica para microfone no celular:** Navegadores mobile exigem HTTPS para reconhecimento de voz (SpeechRecognition). Use **Tailscale** (tailscale serve 8000) ou gere certificados locais com mkcert dentro da pasta certs/ (cert.pem e key.pem) que o start.ps1 ativa HTTPS automaticamente.

## Testes Automatizados

```powershell
cd apps\api
python -m pytest -v
```
