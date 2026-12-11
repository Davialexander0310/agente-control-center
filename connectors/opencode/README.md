# Conector COSMOS para OpenCode

Integração local e gratuita para registrar no COSMOS o ciclo de vida das sessões do OpenCode.

## Compatibilidade

- Implementado para a API V2 de plugins do OpenCode.
- Usa `Plugin.define` e a assinatura `ctx.event.subscribe()`.
- Requer uma versão do OpenCode que disponibilize `@opencode/plugin` e a API V2.
- Não oferece compatibilidade com implementações V1 antigas.

A API V2 é diferente da V1: plugins V1 não executam em V2. Consulte a documentação oficial de migração antes de usar versões antigas ou futuras do host:
https://opencode.ai/docs/build/plugins/migrate-v1/

## O que reporta

- Sessão criada: `session.created`
- Sessão ociosa: `session.idle`
- Sessão encerrada: `session.deleted`
- Execução com falha ou interrompida: `session.execution.failed` e `session.execution.interrupted`

O conector atualiza a sessão no endpoint comum do COSMOS e associa eventos compatíveis à sessão retornada pela API.

## Privacidade

O conector envia apenas o identificador externo da sessão, o título quando disponível, o nome da pasta do projeto e estado/horários.

Não envia prompts, mensagens, conteúdo de arquivos, caminhos absolutos, argumentos/resultados de ferramentas, variáveis de ambiente ou tokens de uso. Não estima custos ou atividade que o OpenCode não reporta.

## Requisitos

- COSMOS em execução e acessível pelo computador que executa OpenCode.
- OpenCode com suporte à API V2 de plugins.
- Variável de ambiente `COSMOS_API_KEY` no processo do OpenCode, com o mesmo valor de `ACC_API_KEY` configurado no COSMOS.
- Opcional: `COSMOS_API_URL` para alterar a URL local padrão.

## Instalação manual no Windows

1. Crie a pasta global de plugins se ainda não existir:
   `%USERPROFILE%\\.config\\opencode\\plugins\\`
2. Copie **os dois arquivos** `cosmos-acc.js` e `cosmos-reporter.mjs` para essa pasta.
3. Configure `COSMOS_API_KEY` no ambiente usado para iniciar o OpenCode. Não coloque a chave em arquivos versionados nem compartilhe seu valor.
4. Reinicie o OpenCode.
5. Inicie uma sessão e confira a aba **Sessões** do COSMOS.

Se o COSMOS estiver em outro computador, use um endereço HTTPS confiável em `COSMOS_API_URL`. Não exponha a API sem proteção à rede.

## Limitações

- A integração acompanha somente os eventos de ciclo de vida listados acima; não é captura completa de todas as atividades.
- Eventos sem identificador de sessão reconhecido são ignorados.
- O estado `idle` significa que o host informou que a sessão está ociosa, não que ela foi encerrada.
- O conector não configura Ollama nem seleciona modelos.
- A validação automatizada cobre o mapeamento e o envio para uma API simulada. A compatibilidade com uma instalação real do OpenCode ainda precisa de teste no Windows.
