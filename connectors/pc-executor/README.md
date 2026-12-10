# ACC Windows Executor — catálogo e fila supervisionada

O processo `pc-executor-01` mantém a presença atualizada por heartbeat e consulta a fila de tarefas do ACC Core.

## Catálogo de ações

O catálogo central fica em `apps/api/app/action_catalog.py` e é compartilhado pelo backend e pelo Executor. Cada entrada informa:

- Identificador estável da ação.
- Título e descrição exibidos no ACC.
- Categoria.
- Plataformas suportadas.
- Classificação de risco.
- Se exige aprovação humana.
- Se está habilitada.

A API expõe as ações habilitadas em `GET /api/v1/tasks/actions`. A tela **Tarefas** carrega esse catálogo e permite selecionar uma ação disponível. A API valida o identificador antes de criar a tarefa; o Executor valida novamente e só chama handlers fixos presentes em sua allowlist local.

## Ações habilitadas

O catálogo atualmente oferece sete ações, todas com aprovação humana obrigatória:

- `open_notepad`: abre o Bloco de Notas.
- `open_calculator`: abre a Calculadora.
- `open_browser`: abre o navegador padrão em `https://example.com`, um endereço fixo de teste; não recebe URLs externas.
- `get_system_info`: consulta sistema operacional, versão, arquitetura e versão do Python.
- `get_running_processes`: lista até 20 nomes de processos e PIDs, sem caminhos ou linhas de comando. Esta ação é classificada como risco médio.
- `get_resource_usage`: consulta carga média da CPU e memória RAM total, livre e usada; classificada como risco médio.\n- `capture_screen`: salva uma captura PNG da tela principal em `%LOCALAPPDATA%\ACC\captures`. A imagem permanece no computador e não é enviada ao ACC Core. Por revelar conteúdo visual potencialmente privado, é classificada como risco alto e sempre exige aprovação.

O fluxo é:

1. O operador seleciona uma das ações habilitadas no catálogo da tela **Tarefas**.
2. A tarefa fica em `pending_approval`.
3. O operador aprova ou rejeita no próprio ACC.
4. Se aprovada, ela entra na fila.
5. O Executor consulta a fila, valida a ação no catálogo, executa o handler permitido e envia o resultado.
6. O ACC registra o resultado e o evento correspondente.

Todas as ações deste primeiro catálogo exigem aprovação humana. O Executor **não** aceita comandos arbitrários, PowerShell, shell, scripts, caminhos ou argumentos enviados pela rede. As ações de abertura usam executáveis fixos ou o navegador padrão em um endereço de teste fixo; nenhuma recebe comandos, URLs, caminhos ou argumentos arbitrários pela rede. A consulta de processos usa `tasklist` e retorna somente nomes e PIDs. As consultas de recursos e a captura usam comandos locais fixos; a captura não envia conteúdo da tela ao backend.

## Pré-requisitos

- ACC Core iniciado na mesma máquina.
- Chave configurada em `apps/api/.env`.
- Python disponível no Windows.

## Iniciar

Na raiz do repositório, em outro terminal PowerShell, execute:

```powershell
.\connectors\pc-executor\start.ps1
```

O script lê a chave de `apps/api/.env` sem exibi-la. O heartbeat é enviado imediatamente e depois a cada 30 segundos. A fila é consultada a cada 2 segundos.

## Testar

1. Atualize o repositório para a branch desta funcionalidade.
2. Reinicie o ACC Core.
3. Inicie o Executor em um segundo terminal.
4. Abra **Tarefas** no ACC.
5. Confira o catálogo e selecione **Aplicativos · Abrir o Bloco de Notas**.
6. Solicite a ação e aprove a tarefa.
7. O Bloco de Notas deve abrir no Windows e a tarefa deve aparecer como concluída.

Para rejeitar, clique em **Rejeitar**. Uma tarefa rejeitada nunca entra na fila.

## Encerrar

Pressione `Ctrl+C` no terminal do Executor. O processo para de enviar heartbeats e de consultar a fila. O ACC estima a presença como inativa após 90 segundos e offline após 180 segundos.

## Limitações conhecidas

- As ações são fixas e limitadas ao catálogo; cada handler precisa existir na allowlist local.
- O catálogo descreve as ações, mas a execução exige um handler explícito no Executor.
- Tarefas pendentes ou aprovadas ainda não retiradas pelo Executor podem ser canceladas no painel. Uma tarefa em execução não pode ser interrompida por cancelamento no ACC.\n- Não há recuperação automática de tarefas interrompidas se o Executor ou o Windows fechar durante a execução.
- O polling é local e autenticado com a chave do ACC.
- Não habilite execução arbitrária de comandos como atalho.
