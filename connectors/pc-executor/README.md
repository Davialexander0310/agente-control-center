# ACC Windows Executor — primeira integração

Este processo conecta o identificador `pc-executor-01` ao ACC Core e mantém sua presença atualizada por heartbeat.

**Escopo desta primeira versão:** conexão e sinal de disponibilidade. Ainda não executa comandos, abre programas, controla o Windows nem coleta CPU/RAM. Essas capacidades serão implementadas separadamente, com permissões e aprovações.

## Pré-requisitos

- ACC Core iniciado na mesma máquina.
- Chave configurada em `apps/api/.env`.
- Python disponível no Windows.

## Iniciar

Na raiz do repositório, em outro terminal PowerShell, execute:

```powershell
.\connectors\pc-executor\start.ps1
```

O script lê a chave de `apps/api/.env` sem exibi-la e inicia o processo. O heartbeat é enviado imediatamente e depois a cada 30 segundos.

## Configuração opcional

Antes de iniciar, é possível definir:

```powershell
$env:ACC_API_BASE_URL = "http://127.0.0.1:8000"
$env:ACC_HEARTBEAT_INTERVAL = "30"
```

O identificador padrão é `pc-executor-01`. Não altere esse identificador se quiser atualizar o registro já existente no painel.

## Encerrar

Pressione `Ctrl+C`. O processo para de enviar heartbeats. O ACC mantém o último horário recebido e estima a presença como inativa após 90 segundos e offline após 180 segundos.

## Próxima etapa

Adicionar ao processo um executor de ações locais com catálogo explícito de operações permitidas, validação, aprovação humana quando necessária e registro dos resultados no ACC. Não habilite execução arbitrária de comandos como atalho.
