# API comum de sessões

A API de sessões permite que conectores opcionais enviem ao ACC um retrato atualizado de uma sessão de agente. O contrato é independente de fornecedor e não exige Claude Code, Cursor, Codex ou qualquer host específico.

Todas as rotas abaixo exigem a autenticação normal do ACC por `X-API-Key` ou sessão web autenticada.

## Atualizar ou registrar uma sessão

`POST /api/v1/sessions`

A chave idempotente é a combinação de `provider` e `external_session_id`. Enviar a mesma combinação novamente atualiza o registro existente, sem duplicar a sessão.

Exemplo:

```json
{
  "provider": "custom-agent",
  "external_session_id": "session-123",
  "agent_id": "my-agent",
  "agent_name": "Meu agente",
  "display_name": "Implementação do recurso",
  "project_name": "Projeto local",
  "model": "model-name",
  "status": "active",
  "started_at": "2026-12-09T10:00:00Z",
  "last_activity_at": "2026-12-09T10:05:00Z",
  "usage": {
    "input_tokens": 1200,
    "output_tokens": 300,
    "cache_read_tokens": 500,
    "cache_write_tokens": 100
  }
}
```

Campos de utilização são contadores cumulativos informados pela fonte, não valores incrementais. Se `usage` não for enviado numa atualização, os valores previamente armazenados são preservados. Quando `usage` for enviado, somente os campos presentes são atualizados; campos omitidos permanecem como estavam. Para limpar um campo, envie-o explicitamente como `null`. O mesmo princípio de atualização parcial vale para `display_name`, `project_name`, `model`, `started_at` e `ended_at`. Campos opcionais anuláveis podem ser limpos enviando `null`; `started_at` permanece sempre definido.

## Consultar sessões

- `GET /api/v1/sessions`
- `GET /api/v1/sessions?provider=custom-agent`
- `GET /api/v1/sessions?status=active`
- `GET /api/v1/sessions?provider=custom-agent&status=active&limit=25`
- `GET /api/v1/sessions/{id}`

Status aceitos: `active`, `idle`, `completed` e `unknown`. O limite de consulta é de 1 a 100 registros.

Eventos de ciclo de vida aceitos incluem `session.started` e `session.ended`. O conector Cursor envia esses eventos quando os hooks correspondentes são disparados.

## Vincular eventos à sessão

O campo opcional `session_id` em `POST /api/v1/events` associa um evento a uma sessão já registrada. O ACC verifica se a sessão pertence ao mesmo `agent_id`; uma associação inválida é rejeitada.

Exemplo:

```json
{
  "agent_id": "my-agent",
  "agent_name": "Meu agente",
  "session_id": "id-interno-da-sessao-no-acc",
  "event_type": "task.started",
  "title": "Iniciou análise"
}
```

- `GET /api/v1/sessions/{id}/events` retorna a linha do tempo da sessão em ordem cronológica.
- `GET /api/v1/events` também inclui `session_id` em cada evento.
- Eventos sem `session_id` continuam aceitos para manter compatibilidade com conectores antigos.
- Eventos associados atualizam `last_activity_at` somente quando têm um horário mais recente.
- O ACC não associa automaticamente eventos antigos por aproximação de horário ou nome; a origem precisa informar o ID da sessão.

## Privacidade e limites

- O contrato recebe nome do projeto, não caminho absoluto do computador.
- Não aceita campos adicionais, prompts ou conteúdo de arquivos.
- Não recebe chaves, credenciais ou variáveis de ambiente.
- Os tokens são opcionais e só devem ser enviados quando a ferramenta de origem realmente os disponibilizar.
- O ACC não calcula cobrança de assinatura a partir desses contadores.
- A sessão representa informação reportada pelo conector. Ela não prova que todas as atividades do agente foram observadas.
- Um host só aparecerá automaticamente se existir um conector ou mecanismo que envie esses dados. A API comum não descobre processos por conta própria.

## Como adicionar outro provedor

Um conector deve mapear os dados disponíveis no host para o contrato acima. Deve manter o identificador externo estável, enviar estados de sessão conhecidos e omitir métricas indisponíveis. Não deve inventar eventos ou valores para preencher campos.
