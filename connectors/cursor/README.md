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

1. Copie `acc_cursor_hook.py` para `%USERPROFILE%\\.cursor\\hooks\\acc_cursor_hook.py`.
2. Configure `ACC_API_KEY` no ambiente do usuário com a chave local do ACC. Não coloque a chave em `hooks.json`, no projeto ou no Git.
3. Configure `ACC_API_BASE_URL` como `http://127.0.0.1:8000`, se o padrão não servir.
4. Mescle os hooks abaixo no arquivo `%USERPROFILE%\\.cursor\\hooks.json`. Preserve os hooks que já existirem.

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

## Testes locais

```powershell
$env:ACC_API_KEY = "chave-de-teste"
python -m unittest discover -s connectors/cursor/tests -v
```

## Limites conhecidos

- Os hooks documentados aqui cobrem o Cursor Desktop/Agents Window; não presumem cobertura equivalente do Cursor CLI, Tab completions ou Cloud Agents.
- Tokens e custos não são reportados: não há métrica de uso incluída neste conector.
- A telemetria depende dos hooks realmente disparados pelo Cursor e da disponibilidade do ACC. Ela não é uma gravação completa de toda atividade.
- O primeiro uso precisa ser configurado na máquina do usuário. O repositório não instala hooks nem altera configurações pessoais automaticamente.
- O conector não bloqueia ferramentas externas. Aprovação e bloqueio só serão anunciados quando houver uma integração de autorização confiável e testada.

Documentação oficial: https://cursor.com/docs/hooks
