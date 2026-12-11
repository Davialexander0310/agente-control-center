# COSMOS — Agent Control Center

[![CI - API Tests](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml/badge.svg)](https://github.com/Davialexander0310/agente-control-center/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket%20%2B%20REST-009688)

Central local-first para observar e organizar agentes de IA com foco em ferramentas gratuitas. O COSMOS reúne sessões e eventos reportados por conectores, descobre runtimes de modelos locais e mantém histórico e governança no próprio computador.

> O projeto está em desenvolvimento. O núcleo não exige assinatura ou API paga. Integrações locais são somente leitura; sessões e atividades de agentes dependem de conectores ou hosts compatíveis. O COSMOS não é um orquestrador autônomo e não promete observar ações que o host não reporte.

## Arquitetura atual

```mermaid
flowchart LR
    L[Ollama / LM Studio / llama.cpp] -->|Inventário local somente leitura| B[API FastAPI]
    A[Hosts gratuitos compatíveis com MCP] -->|Ferramentas via MCP stdio| M[COSMOS MCP Gateway]
    M -->|Eventos, heartbeat e sessões reportadas| B
    A2[Agentes com SDK ou HTTP] -->|Eventos e heartbeat| B
    B --> C[Motor de políticas]
    C --> D[SQLite: agentes, eventos, aprovações e tarefas]
    B --> E[WebSocket autenticado]
    E --> F[Interface web]
    F -->|Criar / aprovar / rejeitar tarefa| B
    B -->|Fila de tarefas aprovadas| G[Windows Executor]
    G -->|Resultado e heartbeat| B
```

## Recursos atuais

- API comum de sessões em `/api/v1/sessions`, independente do provedor, com atualização idempotente e métricas cumulativas opcionais.
- Descoberta somente leitura de modelos locais no Ollama, LM Studio e llama.cpp server, sem chaves de API externas.

- Recepção de eventos de agentes por REST.
- Avaliação de risco por severidade, palavras-chave e limites configurados.
- Registro de agentes, eventos e aprovações em SQLite.
- Decisão humana de aprovações.
- Atualizações de estado por WebSocket.
- Gateway MCP universal para hosts de IA compatíveis, com descoberta automática de ferramentas e registro de capacidades dos agentes.
- SDK Python opcional para agentes que precisam de integração embutida no próprio código.
- Presença do Windows Executor por heartbeat.
- Fila persistente de tarefas com aprovação humana, execução e registro de resultados.
- Catálogo central de ações do Executor, consultado pela interface e validado pelo backend e pelo processo local.
- Interface web com alertas, histórico e controle por voz quando o navegador oferece suporte.

## Integrações gratuitas

Consulte [Integrações locais gratuitas](docs/FREE_LOCAL_INTEGRATIONS.md) para configurar runtimes locais. O gateway MCP é opcional e funciona apenas com hosts que suportem o protocolo; ele não torna gratuito um serviço de IA que seja pago.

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

Para iniciar o Windows Executor, abra outro PowerShell na raiz e execute:

```powershell
.\connectors\pc-executor\start.ps1
```

### Conectar um host de IA pelo MCP

Instale o gateway uma vez:

```powershell
.\connectors\mcp-gateway\install.ps1
```

Depois, adicione o comando `connectors/mcp-gateway/start.ps1` à configuração MCP do seu host de IA, usando o exemplo em `connectors/mcp-gateway/mcp-config.example.json`. O gateway lê a chave local de `apps/api/.env`; não é necessário colocar a chave no arquivo de configuração. Consulte o [guia do gateway MCP](connectors/mcp-gateway/README.md).

## Validação local

Na raiz do repositório, execute o script de validação:

```powershell
.\validate.ps1
```

Ele roda os testes da API, compila os conectores Python e, se Node.js estiver instalado, verifica a sintaxe dos scripts JavaScript do painel. Na CI do GitHub, testes de navegador com Playwright verificam o login, a navegação, a autenticação das rotas e a tela de sessões. Ações que dependem do Windows ou de um host de IA real continuam exigindo validação nesse ambiente.

Para executar somente os testes da API:

```powershell
cd apps\api
python -m pytest -v
```

## Documentação

- [Auditoria de integração da nova interface](docs/ACC_UI_BACKEND_AUDIT.md)
- [Documentação da API](apps/api/README.md)
- [Catálogo e fila do Windows Executor](connectors/pc-executor/README.md)
- [Gateway MCP universal](connectors/mcp-gateway/README.md)
- [Conectando um agente Python pelo SDK](connectors/python-sdk/README.md)
- [Direção do produto](docs/PRODUCT_DIRECTION.md)
- [Integrações locais gratuitas](docs/FREE_LOCAL_INTEGRATIONS.md)
- [Checklist de validação no Windows](docs/WINDOWS_VALIDATION_CHECKLIST.md)
- [Roadmap de implementação](docs/ROADMAP.md)
- [Contrato da API de sessões](docs/SESSION_API.md)

## Execução supervisionada no Windows

A tela **Tarefas** carrega as ações habilitadas por `GET /api/v1/tasks/actions`, lista o histórico recente e permite solicitar, aprovar, rejeitar e cancelar tarefas antes de sua execução. Cada ação possui identificador, título, descrição, categoria, plataformas suportadas, risco e requisito de aprovação.

Todas as ações habilitadas nesta versão exigem aprovação humana. O backend valida o identificador e o Executor confere novamente o catálogo antes de chamar um handler local explicitamente permitido. As ações habilitadas são abrir Notepad/Calculadora/navegador em página fixa, consultar informações do sistema/processos/CPU-RAM e salvar uma captura de tela local. A captura é classificada como risco alto e a imagem não é enviada ao servidor.

O Executor não aceita comandos arbitrários, PowerShell, scripts, shell, caminhos ou argumentos enviados pelo painel. Consulte [a documentação do conector](connectors/pc-executor/README.md) para conhecer o fluxo e suas limitações.


Veja [`connectors/cursor/README.md`](connectors/cursor/README.md) para instalar a integração opcional com Cursor no Windows.
