# Auditoria de integração da nova interface ACC

**Data:** 2026-12-05  
**Base analisada:** branch `main` no momento da auditoria  
**Protótipo de referência:** `acc_agent_control_center.html` enviado na conversa  
**Manual visual:** `acc_guia_de_identidade_visual.md` enviado na conversa

## 1. Conclusão executiva

O backend atual é um núcleo de governança Human-in-the-Loop. Ele recebe eventos de agentes, mantém registros básicos de agentes, aplica políticas de risco, registra aprovações e transmite notificações por WebSocket.

Ele ainda não é o backend completo necessário para todas as telas do novo protótipo. A nova interface deve ser integrada gradualmente às capacidades existentes e só deve apresentar como reais os dados que vierem de uma fonte real.

**Decisão técnica:** preservar FastAPI, SQLAlchemy, SQLite, WebSocket e a estrutura estática atual. Não migrar para React/Vite nem substituir a API existente apenas para acomodar o protótipo.

## 2. O que existe hoje

### Backend

| Recurso | Situação encontrada |
|---|---|
| FastAPI | Implementado em `apps/api/app/main.py` |
| Persistência | SQLite + SQLAlchemy |
| Agentes | Modelo básico: id, nome, status e último contato |
| Eventos | Modelo persistido com tipo, severidade, título, payload e timestamp |
| Aprovações | Modelo persistido com status, descrição, payload e decisão |
| Políticas | Leitura e gravação de `policies.json` |
| WebSocket | Broadcast de eventos de atualização de estado |
| SDK Python | Cliente para envio de eventos e espera por aprovação |
| Executor Windows | Não existe na árvore atual da branch main |
| Tarefas próprias do ACC | Não existe modelo ou API |
| Automações próprias do ACC | Não existe modelo ou API |
| Pareamento PhoneBox | Não existe |
| Telemetria real de hardware | Não existe |

### Rotas atuais

| Método e rota | Uso | Proteção atual observada |
|---|---|---|
| `GET /health` | Saúde da API | Pública |
| `GET /api/v1/policies` | Consultar política | Pública |
| `PUT /api/v1/policies` | Alterar política | Pública |
| `POST /api/v1/events` | Receber evento de agente | X-API-Key |
| `GET /api/v1/agents` | Listar agentes | Pública |
| `POST /api/v1/agents/{id}/resolve` | Resolver estado de erro | Pública |
| `GET /api/v1/events` | Consultar histórico | Pública |
| `GET /api/v1/approvals` | Listar aprovações | Pública |
| `GET /api/v1/approvals/{id}` | Consultar decisão | X-API-Key |
| `POST /api/v1/approvals/{id}/decide` | Aprovar/rejeitar | Pública |
| `WS /ws` | Receber broadcasts | Sem autenticação |

A proteção acima descreve o código encontrado, não uma recomendação. O acesso público às rotas de alteração/decisão e ao WebSocket precisa ser corrigido antes de expor a aplicação à rede.

## 3. Mapeamento das telas do protótipo

| Tela do protótipo | Dados que já podem vir da API | O que ainda falta |
|---|---|---|
| Início | Saúde, agentes, eventos e aprovações | CPU/RAM reais, métricas agregadas e resumo persistente |
| Assistente | Nenhuma capacidade de conversa | Serviço de conversa, sessões, histórico e integração de provedor |
| Agentes | Lista básica, status, último contato e resolução de erro | Registro/descoberta, heartbeat consistente, sessões, comandos, logs detalhados e controles reais |
| Tarefas | Eventos podem indicar início/conclusão | Modelo de tarefa, fila, prioridade, progresso, cancelamento e histórico |
| Executor PC | Nenhuma | Serviço local Windows, catálogo de ações permitidas, aprovação, execução, resultado e auditoria |
| Automações | Políticas não equivalem a automações | Modelo de fluxo, gatilhos, condições, ações, agenda, execução e histórico |
| PhoneBox | Agentes, aprovações e eventos podem alimentar um painel de status | Dispositivos, pareamento seguro, sessões, páginas/widgets e canal de controle |
| Aprovações | Listagem, consulta e decisão já existem | Proteção de rotas, expiração, concorrência, confirmação e retorno ao agente solicitante |
| Atividade | Histórico de eventos já existe | Filtros/paginação, exportação e categorias próprias do ACC |
| Configurações | Políticas parcialmente configuráveis | Persistência de preferências, segurança, integrações, dispositivos e executor |
| Sobre | Conteúdo estático | Nenhuma dependência de backend necessária |

## 4. Problemas prioritários encontrados

### P0 — Segurança antes de ampliar a interface

1. `PUT /api/v1/policies` não exige autenticação.
2. `POST /api/v1/approvals/{id}/decide` não exige autenticação.
3. `POST /api/v1/agents/{id}/resolve` não exige autenticação.
4. Listagens de agentes, eventos e aprovações estão públicas.
5. O WebSocket aceita qualquer conexão e transmite atualizações.
6. CORS está configurado com origem `*` e credenciais habilitadas.
7. O SDK em `connectors/python-sdk/acc_client.py` contém uma chave padrão fixa no código.
8. A documentação de `apps/api/README.md` mostra uma chave de exemplo como se fosse utilizável; isso deve ser substituído por instruções para configurar uma chave própria.

A chave compartilhada atual não deve ser simplesmente colocada no JavaScript do navegador: qualquer usuário com acesso à página poderia extraí-la. A interface servida pela própria API precisa de uma estratégia de sessão local segura ou de um mecanismo equivalente, enquanto os agentes continuam usando credenciais de integração.

### P1 — Integridade e confiabilidade

1. `event_id` é chave primária, mas a API não trata explicitamente eventos duplicados/reenvios.
2. A decisão de aprovação e o estado do agente são atualizados sem autenticação e sem controle de concorrência além da verificação simples de status.
3. A rota de decisão registra a aprovação como `task.completed`, embora não exista confirmação de que a ação externa realmente foi executada.
4. Resolver um agente grava um evento `task.completed`; isso mistura resolução de incidente com conclusão de tarefa.
5. O status do agente é alterado por cada evento recebido; heartbeat e estado online/offline ainda não possuem regra de expiração.
6. O limite de `GET /api/v1/events` não possui validação explícita de faixa.
7. A configuração SQLite usa caminho relativo ao diretório de execução, o que pode criar bancos diferentes dependendo de como o servidor é iniciado.

### P1 — Qualidade do repositório

- Há arquivos `__pycache__` e `.pyc` versionados em `apps/api/tests`, apesar de o `.gitignore` já listar esses padrões.
- O `.gitignore` contém entradas duplicadas.
- O SDK Python contém uma chave padrão embutida; remover esse fallback e exigir configuração explícita.
- O README principal ainda descreve principalmente a experiência Jarvis/LED e precisa ser atualizado depois que a integração de interface estiver estabilizada.

## 5. Ordem de implementação recomendada

### Etapa 1 — Base segura

- Centralizar autenticação e autorização das rotas.
- Proteger mutações e dados privados.
- Criar autenticação adequada para a interface local sem embutir segredo no JavaScript.
- Autenticar WebSocket.
- Restringir CORS à origem efetivamente usada.
- Corrigir SDK e documentação de configuração.
- Adicionar testes para ausência de credenciais, credenciais inválidas e acesso autorizado.

### Etapa 2 — Conectar a interface ao que já existe

- Manter o novo design como base visual.
- Substituir dados simulados de agentes, aprovações e atividade por chamadas reais.
- Usar WebSocket para disparar atualização dos dados, mantendo REST como fonte de verdade.
- Marcar telemetria ainda simulada como indisponível/não conectada; não gerar CPU/RAM aleatórias na interface integrada.
- Não apresentar botões de ação simulada como controles reais.

### Etapa 3 — Construir capacidades faltantes

1. Tarefas e sessões.
2. Executor Windows com allowlist, validação, aprovação e auditoria.
3. Registro e conectores de agentes.
4. Automações.
5. Pareamento PhoneBox e widgets.
6. Telemetria local real e preferências persistentes.

## 6. Regras para a integração visual

- Preservar os tokens, cores, tipografia, emblema, geometria e regras do manual visual.
- Manter a arquitetura flat e evitar cards excessivos, brilho e gradientes decorativos.
- Preservar a aplicação estática atual até a nova interface estar integrada e testada.
- Não transformar dados de demonstração em dados reais por meio de rótulos ambíguos.
- Toda ação perigosa deve passar por política e aprovação humana.
- O backend deve ser a fonte de verdade; o navegador não deve inventar status.
- Não conectar ou executar agentes externos sem identificar a capacidade real e a autorização disponível.

## 7. Testes existentes e lacunas

A suíte atual em `apps/api/tests/test_api.py` cobre saúde, ausência de chave ao enviar eventos, autoaprovação, escalonamento/aprovação e resolução de agente.

Ela não cobre a proteção das rotas de leitura e mutação, autenticação WebSocket, CORS, eventos duplicados, concorrência de decisões, expiração de agentes, persistência do banco fora do diretório de execução nem qualquer tela da nova interface.

O CI executa os testes da API com Python 3.12. A auditoria do código não equivale a uma execução desses testes: eles ainda precisam ser rodados na branch de trabalho após cada alteração.

## 8. Arquivos analisados

- `apps/api/app/main.py`
- `apps/api/app/database.py`
- `apps/api/app/models.py`
- `apps/api/app/policy.py`
- `apps/api/app/ws.py`
- `apps/api/app/schemas/events.py`
- `apps/api/tests/test_api.py`
- `apps/api/requirements.txt`
- `apps/web/index.html`
- `apps/web/manifest.json`
- `connectors/python-sdk/acc_client.py`
- `examples/acc_client.py`
- `start.ps1`
- `.github/workflows/ci.yml`
- `.gitignore`
- `README.md`
- `apps/api/README.md`

O protótipo HTML e o manual visual foram inspecionados como referências fornecidas pelo usuário; eles ainda não fazem parte da árvore do repositório.
