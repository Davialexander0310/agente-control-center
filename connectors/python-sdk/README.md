# Python SDK — Integração de agentes ao ACC

O SDK conecta um agente Python existente ao Agent Control Center sem exigir que o agente seja reescrito. Ele envia eventos, solicita aprovação humana e mantém a presença via heartbeat.

## Requisitos

- Python 3.10+
- ACC Core iniciado
- Chave de integração de `apps/api/.env` configurada no ambiente como `ACC_API_KEY`
- `acc_client.py` disponível no caminho de importação do agente

Não coloque a chave no código nem no repositório. Para desenvolvimento local no PowerShell:

```powershell
$env:ACC_API_KEY = "sua-chave-do-ACC"
$env:ACC_API_BASE_URL = "http://127.0.0.1:8000"
```

## Conectar e emitir eventos

```python
import os
from acc_client import ACCClient

acc = ACCClient(
    base_url=os.getenv("ACC_API_BASE_URL", "http://127.0.0.1:8000"),
    api_key=os.getenv("ACC_API_KEY"),
)

AGENT_ID = "meu-agente-01"
AGENT_NAME = "Meu Agente Python"

acc.heartbeat(AGENT_ID, AGENT_NAME, capabilities=["research", "summarization"])
acc.emit(
    agent_id=AGENT_ID,
    agent_name=AGENT_NAME,
    event_type="task.started",
    title="Agente iniciou uma execução",
    severity="info",
    payload={"task_ref": "job-123"},
)
```

Eventos podem ser associados explicitamente a uma sessão existente passando o ID interno retornado por `report_session`:

```python
session = acc.report_session(
    provider="custom-agent",
    external_session_id="session-123",
    agent_id=AGENT_ID,
    agent_name=AGENT_NAME,
    status="active",
)

acc.emit(
    agent_id=AGENT_ID,
    agent_name=AGENT_NAME,
    event_type="task.started",
    title="Iniciou implementação",
    session_id=session["id"],
)
```

O vínculo é opcional e validado pelo Core para impedir que um agente associe eventos à sessão de outro agente.

## Reportar sessões

O SDK oferece `report_session` para criar ou atualizar uma sessão no contrato comum do ACC. A combinação de provedor e identificador externo é idempotente.

```python
acc.report_session(
    provider="custom-agent",
    external_session_id="session-123",
    agent_id=AGENT_ID,
    agent_name=AGENT_NAME,
    status="active",
    display_name="Implementação do recurso",
    project_name="Projeto local",
    model="modelo-informado-pelo-host",
    usage={"input_tokens": 1200, "output_tokens": 300},
)
```

Envie apenas campos que o host realmente disponibiliza. Os contadores de utilização são totais cumulativos reportados pela fonte. O SDK não descobre sessões sozinho e não coleta prompts, conteúdo de arquivos ou caminhos locais completos.

## Heartbeat contínuo

```python
acc.start_heartbeat(AGENT_ID, AGENT_NAME, interval=30, capabilities=["research", "summarization"])

try:
    # Execute o trabalho normal do seu agente aqui.
    run_agent()
finally:
    acc.stop_heartbeat(AGENT_ID)
```

O intervalo padrão é de 30 segundos e o mínimo aceito pelo SDK é de 5 segundos. Falhas de envio são registradas no logger Python; o SDK continua tentando no próximo ciclo.

## Aprovação humana antes de uma ação sensível

```python
approved = acc.request_approval(
    agent_id=AGENT_ID,
    agent_name=AGENT_NAME,
    title="Solicitação de ação sensível",
    description="Explique o que o agente pretende fazer e por quê.",
    payload={"requires_human": True},
    timeout=300,
)

if approved:
    perform_sensitive_action()
else:
    skip_sensitive_action()
```

A aprovação apenas comunica a decisão ao agente; o próprio agente deve verificar o retorno e respeitar a recusa. Não envie senhas, tokens, dados pessoais ou conteúdo secreto no título, descrição ou payload dos eventos.

## Template executável

Há um template em `examples/agent_integration_template.py`. Ele demonstra heartbeat, evento de início/conclusão e captura de erros. Substitua `run_agent_work()` pela rotina real do seu agente; o exemplo não inclui nem simula um provedor de LLM.

## Modelo de integração

1. Crie um identificador estável para cada agente.
2. Inicialize `ACCClient` com a chave obtida por variável de ambiente.
3. Inicie heartbeat em segundo plano durante a vida do agente.
4. Emita eventos de início, conclusão e erro sem incluir segredos.
5. Para operações sensíveis, chame `request_approval` e só prossiga se retornar `True`.
6. Encerre o heartbeat em um bloco `finally`.

O heartbeat aceita uma lista opcional de capacidades, que fica registrada no ACC e pode ser atualizada sem alterar o código do backend. Para hosts de IA que suportam MCP, prefira o [gateway universal](../mcp-gateway/README.md), que evita integrar o SDK manualmente no fluxo do agente.

O SDK é uma ponte de observabilidade e aprovação: ele não injeta automaticamente o ACC no processo de raciocínio de um modelo, nem controla ferramentas privadas do provedor. Para isso, a integração precisa chamar o SDK no fluxo do agente.

## Regras de presença no ACC

- Até 90 segundos desde o último heartbeat: `online`
- Mais de 90 até 180 segundos: `inactive`
- Mais de 180 segundos: `offline`
- Sem heartbeat recebido: `unknown` (sem sinal)

Esses estados são estimativas baseadas exclusivamente no último heartbeat. Eventos de tarefa atualizam `last_seen` e não alteram a presença. O heartbeat indica conectividade com o ACC Core, mas não garante que o agente esteja executando uma tarefa ou saudável internamente.

O endpoint `POST /api/v1/agents/heartbeat` exige a mesma autenticação por API key dos demais endpoints privados. O ACC mantém `last_heartbeat` separado de `last_seen`; bancos SQLite existentes recebem a nova coluna automaticamente na inicialização.
