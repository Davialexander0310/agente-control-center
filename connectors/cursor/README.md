# Conector Cursor Hooks

Este conector usa os hooks oficiais do Cursor para enviar ao ACC eventos de ciclo de vida e atividade de ferramentas.

## O que é observado

- Início e encerramento de sessões.
- Nome da ferramenta utilizada e duração, quando informada pelo Cursor.
- Projeto (somente o nome da pasta) e modelo selecionado, quando disponíveis.
- Falhas de ferramentas, sem copiar o conteúdo do erro.

**Privacidade por padrão:** prompts, transcrições, comandos, argumentos, saídas de ferramentas, conteúdo de arquivos, caminhos completos e e-mails não são enviados. O conector é observacional e funciona em modo fail-open: se o ACC estiver indisponível, o Cursor continua funcionando normalmente.

## Requisitos

- Cursor Desktop com suporte a Hooks (Agents Window).
- Python 3.10+ disponível no PATH.
- ACC Core acessível localmente.
- `ACC_API_KEY` e, opcionalmente, `ACC_API_BASE_URL` configuradas no ambiente do usuário.

## Instalação global no Windows

1. Na pasta `connectors/cursor` deste repositório, clique com o botão direito em `install.bat` e escolha **Executar** (ou execute `install.ps1` no PowerShell).
2. O instalador faz backup do `hooks.json` existente, copia o conector e mescla os eventos do ACC sem apagar os hooks que você já configurou.
3. Ele pede a chave de acesso do ACC e salva como variável de ambiente do usuário do Windows. A chave não é gravada no arquivo de configuração nem no repositório.
4. O endereço padrão é `http://127.0.0.1:8000`. Se o ACC estiver em outro endereço, defina `ACC_API_BASE_URL` nas variáveis de ambiente do Windows.
5. Feche e abra o Cursor para que ele herde as novas variáveis de ambiente.

```json
{
  "version": 1,
  "hooks": {
    "sessionStart": [
      { "command": "python \"$HOME/.cursor/hooks/acc_cursor_hook.py\"", "timeout": 5 }
    ],
    "sessionEnd": [
      { "command": "python \"$HOME/.cursor/hooks/acc_cursor_hook.py\"", "timeout": 5 }
    ],
    "postToolUse": [
      { "command": "python \"$HOME/.cursor/hooks/acc_cursor_hook.py\"", "timeout": 5 }
    ],
    "postToolUseFailure": [
      { "command": "python \"$HOME/.cursor/hooks/acc_cursor_hook.py\"", "timeout": 5 }
    ],
    "stop": [
      { "command": "python \"$HOME/.cursor/hooks/acc_cursor_hook.py\"", "timeout": 5 }
    ]
  }
}
```

O Cursor observa alterações no arquivo de configuração. Se os hooks não aparecerem, confira a saída **View → Output → Hooks** e confirme que `python` funciona no mesmo terminal do Cursor.

## Como confirmar a conexão\n\nDepois de reiniciar o Cursor e iniciar uma conversa no Agents Window, o agente `Cursor (local)` deve aparecer na área de Agentes e a conversa deve aparecer em Sessões. Faça uma chamada simples de ferramenta e confira a linha do tempo. Se não aparecer, abra **View → Output → Hooks** no Cursor. O conector não lê nem envia prompts, comandos, argumentos ou saídas.\n\n## Testes locais

```powershell
$env:ACC_API_KEY = "chave-de-teste"
python -m unittest discover -s connectors/cursor/tests -v
```

## Limites conhecidos

- Os hooks documentados aqui cobrem o Cursor Desktop/Agents Window. `sessionStart` e `sessionEnd` são limites da conversa no editor; Cloud Agents não oferecem esses mesmos limites de sessão, e o Cursor CLI não foi validado por este conector.
- Tokens e custos não são reportados: não há métrica de uso incluída neste conector.
- A telemetria depende dos hooks realmente disparados pelo Cursor e da disponibilidade do ACC. Ela não é uma gravação completa de toda atividade.
- O primeiro uso precisa ser configurado na máquina do usuário. O repositório não instala hooks nem altera configurações pessoais automaticamente.
- O conector não bloqueia ferramentas externas. Aprovação e bloqueio só serão anunciados quando houver uma integração de autorização confiável e testada.

Documentação oficial: https://cursor.com/docs/hooks
