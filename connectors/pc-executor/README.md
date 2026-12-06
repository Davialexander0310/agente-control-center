# ACC Windows Executor — fila supervisionada

O processo `pc-executor-01` mantém a presença atualizada por heartbeat e consulta a fila de tarefas do ACC Core.

## Escopo atual

A primeira ação real permitida é **abrir o Bloco de Notas do Windows**. O fluxo é:

1. O operador solicita a ação na tela **Tarefas** do ACC.
2. A tarefa fica em `pending_approval`.
3. O operador aprova ou rejeita no próprio ACC.
4. Se aprovada, ela entra na fila.
5. O Executor consulta a fila, executa a ação permitida e envia o resultado.
6. O ACC registra o resultado e o evento correspondente.

O Executor **não** aceita comandos arbitrários, PowerShell, shell, scripts, caminhos ou argumentos enviados pela rede. A ação é uma operação fixa no código: `open_notepad`, executada com `subprocess.Popen(["notepad.exe"])` sem shell.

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

## Configuração opcional

```powershell
$env:ACC_API_BASE_URL = "http://127.0.0.1:8000"
$env:ACC_HEARTBEAT_INTERVAL = "30"
$env:ACC_TASK_POLL_INTERVAL = "2"
```

O identificador padrão é `pc-executor-01`. Não o altere se quiser atualizar o registro já existente no painel.

## Testar

1. Atualize o repositório para a branch desta funcionalidade.
2. Reinicie o ACC Core.
3. Inicie o Executor em um segundo terminal.
4. Abra **Tarefas** no ACC e clique em **Solicitar ação segura**.
5. Clique em **Aprovar** na tarefa criada.
6. O Bloco de Notas deve abrir no Windows e a tarefa deve aparecer como concluída.

Para rejeitar, clique em **Rejeitar**. Uma tarefa rejeitada nunca entra na fila de execução.

## Encerrar

Pressione `Ctrl+C` no terminal do Executor. O processo para de enviar heartbeats e de consultar a fila. O ACC estima a presença como inativa após 90 segundos e offline após 180 segundos.

## Limitações conhecidas

- Apenas a ação fixa `open_notepad` está habilitada.
- Não há cancelamento de tarefa já iniciada nesta versão.
- Não há recuperação automática de tarefas que estavam em execução se o Executor for encerrado abruptamente.
- O polling é local e autenticado com a chave do ACC.
- Não habilite execução arbitrária de comandos como atalho.
