# Conector COSMOS para OpenCode

Integração local e gratuita para registrar no COSMOS o ciclo de vida das sessões e execuções do OpenCode.

## Compatibilidade

- Implementado para a API V2 de plugins do OpenCode.
- Usa `Plugin.define` e a assinatura assíncrona `ctx.event.subscribe()`.
- Requer uma versão do OpenCode que disponibilize `@opencode/plugin` e a API V2.
- Não oferece compatibilidade com implementações V1 antigas.

A API V2 é diferente da V1: plugins V1 não executam em V2. Consulte:
https://opencode.ai/docs/build/plugins/migrate-v1/

## Eventos reportados

| Evento OpenCode V2 | Estado no COSMOS | Evento no COSMOS |
|---|---|---|
| `session.created` | Ocioso | `session.started` |
| `session.execution.started` | Ativo | `task.started` (ciclo de execução iniciado) |
| `session.execution.succeeded` | Ocioso | `task.completed` (ciclo de execução concluído) |
| `session.execution.failed` | Ocioso | `error.raised` |
| `session.execution.interrupted` | Ocioso | `error.raised` |
| `session.idle` | Ocioso | Sem evento adicional |
| `session.model.selected` | Mantém o estado atual | Atualiza o modelo reportado |
| `session.usage.updated` | Mantém o estado atual | Atualiza entrada, saída, raciocínio e cache reportados |
| `session.deleted` | Concluído | `session.ended` |

A integração usa o formato V2 real dos eventos, em que o identificador fica em `event.data.sessionID`. Cada par `session.execution.started` / `session.execution.succeeded` representa um ciclo de execução reportado pelo OpenCode; uma mesma sessão pode conter vários ciclos. O conector preserva cada evento com ID de origem distinto e não os trata como tarefas independentes comprovadas.

## Privacidade

O conector envia somente o identificador externo da sessão, o título quando disponível, o nome da pasta do projeto e estado/horários.

Não envia prompts, mensagens, conteúdo de arquivos, caminhos absolutos, argumentos/resultados de ferramentas, conteúdo de raciocínio, variáveis de ambiente ou dados de custo. Envia somente contagens numéricas de tokens que o OpenCode disponibiliza: entrada, saída, raciocínio e cache de leitura/escrita. Não estima valores ausentes nem custos.

## Requisitos

- COSMOS em execução e acessível pelo computador que executa OpenCode.
- OpenCode com suporte à API V2 de plugins.
- Variável de ambiente `COSMOS_API_KEY` no processo do OpenCode, com o mesmo valor de `ACC_API_KEY` configurado no COSMOS.
- Opcional: `COSMOS_API_URL` para alterar a URL local padrão.

## Instalação manual no Windows

O OpenCode V2 descobre plugins globais diretamente em:

`%USERPROFILE%\\.config\\opencode\\plugins\\`

1. Crie a pasta acima se ainda não existir.
2. Copie os arquivos `cosmos-acc.js` e `cosmos-reporter.mjs` para ela.
3. Configure `COSMOS_API_KEY` no ambiente usado para iniciar o OpenCode. Não coloque a chave em arquivos versionados nem compartilhe seu valor.
4. Reinicie o OpenCode.
5. Confira se o plugin aparece nos plugins carregados e crie uma sessão.
6. Confira a aba **Sessões** do COSMOS.

Os arquivos precisam ficar juntos porque o plugin importa o módulo `cosmos-reporter.mjs`.

Se o COSMOS estiver em outro computador, use um endereço HTTPS confiável em `COSMOS_API_URL`. Não exponha a API sem proteção à rede.

## Limitações conhecidas

- O stream de eventos do OpenCode é volátil: eventos podem ser perdidos durante uma desconexão.
- O conector deduplica IDs em memória durante a execução e envia o ID de origem ao núcleo; a API trata reenvios com o mesmo ID como idempotentes, inclusive após reinicialização.
- O nome da sessão é definido no evento de criação, usando um título real quando disponível; rótulos transitórios dos eventos de execução nunca substituem essa identidade.
- As mensagens com acentos no plugin são escritas com escapes Unicode para evitar corrupção de caracteres em cópias feitas pelo Windows PowerShell 5.1.
- A integração acompanha ciclo de vida, modelo selecionado e uso reportado pelo OpenCode. As categorias de tokens são preservadas separadamente; o painel mostra a soma dos campos disponíveis e marca o resultado como parcial quando alguma categoria não foi reportada. Essa soma não representa custo nem estimativa de tokens únicos. A integração não é captura completa de todas as atividades.
- A validação automatizada cobre o mapeamento e o envio para uma API simulada. O carregamento com uma instalação real do OpenCode ainda precisa de teste no Windows.
