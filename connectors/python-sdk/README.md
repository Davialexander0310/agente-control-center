# Python SDK — Heartbeat

O heartbeat informa periodicamente ao ACC Core que uma instância continua em contato. Ele é separado dos eventos de tarefas e não exige gerar um evento no histórico a cada sinal.

## Envio manual

```python
from acc_client import ACCClient

acc = ACCClient(
    base_url="http://localhost:8000",
    api_key="SUA_ACC_API_KEY",
)

acc.heartbeat(
    agent_id="meu-agente-01",
    agent_name="Meu Agente",
)
```

## Envio automático em segundo plano

```python
from acc_client import ACCClient
import time

acc = ACCClient(
    base_url="http://localhost:8000",
    api_key="SUA_ACC_API_KEY",
)

acc.start_heartbeat(
    agent_id="meu-agente-01",
    agent_name="Meu Agente",
    interval=30,
)

try:
    # Execute o trabalho normal do agente aqui.
    while True:
        time.sleep(1)
finally:
    acc.stop_heartbeat("meu-agente-01")
```

O intervalo padrão é de 30 segundos e o mínimo aceito pelo SDK é de 5 segundos. Falhas de envio são registradas no logger Python; o SDK continua tentando no próximo ciclo.

## Regras de presença no ACC

- Até 90 segundos desde o último heartbeat: `online`
- Mais de 90 até 180 segundos: `inactive`
- Mais de 180 segundos: `offline`
- Sem heartbeat recebido: `unknown` (sem sinal)

Esses estados são estimativas baseadas exclusivamente no último heartbeat. Eventos de tarefa atualizam `last_seen` e não alteram a presença. O heartbeat indica conectividade com o ACC Core, mas não garante que o agente esteja executando uma tarefa ou saudável internamente.

O endpoint `POST /api/v1/agents/heartbeat` exige a mesma autenticação por API key dos demais endpoints privados. O ACC mantém `last_heartbeat` separado de `last_seen`; bancos SQLite existentes recebem a nova coluna automaticamente na inicialização.
