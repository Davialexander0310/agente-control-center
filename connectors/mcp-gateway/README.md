# ACC MCP Gateway — integração universal de agentes

O ACC oferece um único gateway baseado no **Model Context Protocol (MCP)**. Qualquer host de IA compatível com MCP pode descobrir as ferramentas do ACC sem um adaptador específico para Gemini, Claude, Codex, Cursor ou outro provedor.

A integração acontece no nível do protocolo, não no nível do modelo. O host MCP inicia o processo local do gateway por stdio; o gateway autentica no ACC Core usando a chave que já existe em `apps/api/.env`.

## O que isso resolve

- Um gateway e um conjunto de ferramentas para todos os hosts compatíveis com MCP.
- Descoberta automática das ferramentas e respectivos parâmetros pelo host.
- Registro do agente, heartbeat, eventos, pedidos de aprovação e solicitação de ações locais.
- Registro persistente das capacidades anunciadas por cada agente; elas aparecem em `GET /api/v1/agents` e podem ser atualizadas a qualquer momento.
- Sem SDK específico por provedor e sem enviar a chave do ACC ao modelo como texto.
- As ações locais continuam limitadas ao catálogo fixo do Executor e exigem aprovação humana.

## Instalação no Windows

Na raiz do repositório, execute uma vez:

```powershell
.\connectors\mcp-gateway\install.ps1
```

O script instala o SDK oficial MCP no ambiente Python do ACC. O ACC Core precisa estar ativo para que as ferramentas consigam consultar o backend.

## Configuração do host MCP

Copie o conteúdo de `mcp-config.example.json` para o arquivo de configuração MCP do seu aplicativo e substitua o caminho de exemplo pelo caminho absoluto do repositório no seu computador.

O host deve iniciar o comando:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\caminho\agente-control-center\connectors\mcp-gateway\start.ps1"
```

O script lê `ACC_API_KEY` de `apps/api/.env` e não imprime a chave. O transporte stdio é local: não abra uma porta de rede nem exponha a chave do Core.

Reinicie o host MCP para carregar as ferramentas. A configuração exata e o local do arquivo variam entre aplicativos, mas o processo e o gateway são os mesmos.

## Ferramentas descobertas automaticamente

| Ferramenta | Função |
|---|---|
| `acc_register_agent` | Registra nome/ID e inicia heartbeat enquanto a conexão MCP estiver ativa. |
| `acc_report_event` | Envia início, conclusão ou falha e pode vinculá-los a uma sessão existente. |
| `acc_report_session` | Cria ou atualiza uma sessão quando o host fornece um identificador estável e metadados confiáveis. |
| `acc_request_human_approval` | Aguarda decisão humana no painel antes de prosseguir. |
| `acc_list_agents` | Lista agentes e presença. |
| `acc_list_computer_actions` | Descobre as ações locais disponíveis. |
| `acc_request_computer_action` | Solicita uma ação local, que fica pendente de aprovação humana. |

O agente deve chamar `acc_register_agent` no início da sessão e depois usar as ferramentas conforme necessário. Quando o host fornecer um identificador estável e estado de sessão, use `acc_report_session` para atualizar a sessão. O campo `provider` identifica o host/conector (por exemplo, `cursor`, `codex` ou `custom-agent`); não invente tokens ou metadados indisponíveis. A lista `capabilities` é enviada no heartbeat e persistida pelo Core; não existe uma lista fixa de agentes ou de capacidades codificada no gateway. O heartbeat para quando o processo do gateway termina; a presença expira naturalmente no ACC.

## Limites importantes

- MCP padroniza a conexão entre um host de IA e ferramentas externas. Ele não injeta o ACC em um agente que não tenha suporte a MCP ou a chamadas HTTP.
- Para um host sem suporte a MCP, a alternativa é implementar o protocolo HTTP público do ACC; não é necessário criar um conector por modelo.
- A conexão MCP fornece ferramentas ao agente, mas não torna automaticamente todos os agentes trabalhadores intercambiáveis. A atribuição dinâmica, capacidades persistentes e coordenação entre agentes são uma camada posterior do ACC.
- O gateway não executa comandos arbitrários. Ações do computador são sempre escolhidas do catálogo allowlist e aprovadas no painel.
- A chave de API permanece local no arquivo de ambiente. Não a cole em prompts, eventos ou configurações compartilhadas.

## Protocolo

Implementado sobre o SDK Python oficial do Model Context Protocol, com transporte stdio. Consulte a documentação oficial em https://py.sdk.modelcontextprotocol.io/.
