# Conector COSMOS para OpenCode

Conector local e gratuito que envia ao COSMOS metadados de ciclo de vida das sessões do OpenCode.

## O que reporta

- Início de sessão (`session.created`)
- Sessão ociosa (`session.idle`)
- Encerramento (`session.deleted`)
- Erro reportado pelo host (`session.error`)

O conector usa a API comum de sessões já existente no COSMOS. Ele não executa tarefas por conta própria e não transforma o OpenCode em um executor remoto.

## Privacidade

O conector envia somente identificador externo da sessão, nome do host, título da sessão quando disponível, nome da pasta do projeto e estado/horários.

Não envia prompts, mensagens, conteúdo de arquivos, caminhos absolutos, argumentos de ferramentas, resultados de ferramentas, variáveis de ambiente ou tokens de uso. Não tenta inferir tokens, custos ou atividade que o OpenCode não reporta.

## Requisitos

- COSMOS em execução e acessível pelo computador que executa OpenCode.
- OpenCode com suporte ao formato de plugin V1.
- Variável de ambiente `COSMOS_API_KEY` configurada no processo do OpenCode, com o mesmo valor de `ACC_API_KEY` do COSMOS.
- Opcional: `COSMOS_API_URL` para alterar a URL local padrão.

## Instalação manual no Windows

1. Copie `cosmos-acc.js` para a pasta global de plugins do OpenCode:
   `%USERPROFILE%\\.config\\opencode\\plugins\\cosmos-acc.js`
2. Configure `COSMOS_API_KEY` no ambiente usado para iniciar o OpenCode. Não coloque a chave em arquivos versionados nem compartilhe seu valor.
3. Reinicie o OpenCode.
4. Inicie e encerre uma sessão de teste.
5. No COSMOS, abra **Sessões** e atualize a lista.

Se o COSMOS estiver em outro computador, configure `COSMOS_API_URL` para um endereço HTTPS confiável e mantenha a chave protegida. Não exponha a API sem proteção à rede.

## Limitações

- O primeiro corte acompanha o ciclo de vida reportado pelo plugin; não é captura integral de cada ação.
- O evento de sessão pode variar entre versões do OpenCode. O conector ignora eventos sem identificador reconhecível.
- O status `idle` significa que o host reportou a sessão ociosa, não necessariamente encerrada.
- Este conector não configura o Ollama nem seleciona modelos. A escolha do modelo continua sendo feita no OpenCode.
- A API comum do COSMOS valida a sessão e armazena eventos; o painel apresenta os dados reportados pelo host.
