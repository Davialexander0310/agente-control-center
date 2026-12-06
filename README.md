# Agent Control Center (ACC)

[![CI - API Tests](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml/badge.svg)](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket%20%2B%20REST-009688)

Núcleo local de governança Human-in-the-Loop para supervisionar agentes de IA. O ACC recebe eventos, aplica políticas, registra solicitações de aprovação e apresenta alertas em uma interface web que também pode ser aberta em um celular.

> O repositório está em desenvolvimento. O núcleo atual oferece eventos, agentes básicos, políticas, aprovações e WebSocket. Existe um conector inicial do Windows Executor que mantém a presença via heartbeat; execução de ações locais, automações completas, tarefas próprias e pareamento PhoneBox ainda estão em desenvolvimento.

## Arquitetura atual

```mermaid
flowchart LR
    A[Agentes e integrações] -->|POST /api/v1/events + X-API-Key| B[API FastAPI]
    B --> C[Motor de políticas]
    C --> D[SQLite: agentes, eventos e aprovações]
    B --> E[WebSocket autenticado]
    E --> F[Interface web]
    F -->|Aprovar / rejeitar| B
```

## Recursos atuais

- Recepção de eventos de agentes por REST.
- Avaliação de risco por severidade, palavras-chave e limites configurados.
- Registro de agentes, eventos e aprovações em SQLite.
- Decisão humana de aprovações.
- Atualizações de estado por WebSocket.
- SDK Python para enviar eventos, aguardar decisões e manter heartbeat.
- Conector inicial do Windows Executor para registrar presença do processo local no ACC (sem executar comandos nesta versão).
- Interface web com alertas, histórico e controle por voz quando o navegador oferece suporte.

## Segurança e acesso

- A API exige X-API-Key nas integrações e rotas privadas.
- O painel troca a chave por uma sessão temporária em cookie HttpOnly e SameSite=Strict.
- Sessões do painel expiram após 8 horas.
- O WebSocket exige sessão autenticada.
- A rota /health permanece pública.
- O inicializador cria uma chave aleatória na primeira execução e salva em apps/api/.env.

Não publique a chave nem a coloque no JavaScript. HTTP não protege o tráfego em redes não confiáveis; use HTTPS quando acessar o painel por uma rede que não seja totalmente confiável.

## Como executar no Windows

1. Execute ` .\\start.ps1 ` na raiz do repositório.
2. Na primeira execução, copie a chave gerada no terminal e guardada em `apps/api/.env`.
3. Abra o endereço local exibido pelo inicializador e informe a chave na tela de login.
4. Configure a variável de ambiente `ACC_API_KEY` nos agentes que serão conectados.

## Testes

```powershell
cd apps\\api
python -m pytest -v
```

## Documentação

- [Auditoria de integração da nova interface](docs/ACC_UI_BACKEND_AUDIT.md)
- [Documentação da API](apps/api/README.md)


## Execução supervisionada no Windows

O ACC possui uma fila inicial de tarefas para o conector `pc-executor-01`. Na tela **Tarefas**, o operador pode solicitar a ação fixa **Abrir o Bloco de Notas**, aprová-la ou rejeitá-la e acompanhar o resultado.

O Executor consulta apenas tarefas aprovadas e executa uma lista explícita de ações permitidas. Nesta versão, não existe execução de comandos arbitrários, PowerShell ou scripts enviados pelo painel. Consulte [a documentação do conector](connectors/pc-executor/README.md) para iniciar e testar o fluxo.

**Limitação:** esta é a primeira ação real integrada. Outras capacidades do Executor ainda não estão implementadas.
