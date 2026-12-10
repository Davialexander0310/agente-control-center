# Instruções de desenvolvimento do ACC

Antes de alterar o projeto, leia este arquivo e `.agents/skills/acc-development/SKILL.md`.

## Direção do produto

O Agent Control Center é uma camada local, independente de fornecedor, para visibilidade, governança e auditoria de agentes de IA. Não depende de Claude Code, Cursor, Codex ou qualquer host específico.

## Regras obrigatórias

- Preserve a arquitetura local-first e o funcionamento offline/local sempre que possível.
- Não introduza serviços pagos, telemetria externa ou dependências de nuvem sem solicitação explícita.
- Não trate eventos voluntariamente enviados por um agente como prova de que todas as suas ações foram observadas.
- Diferencie observabilidade, aprovação e bloqueio efetivo. Nunca anuncie bloqueio sem interceptação confiável.
- Não armazene prompts, conteúdo de arquivos, segredos, variáveis de ambiente ou caminhos locais completos sem necessidade clara.
- Integrações devem ser opcionais e seguir contratos comuns; não crie dependência obrigatória de um provedor.
- Preserve compatibilidade com instalações existentes e faça migrações seguras.
- Não remova funcionalidades existentes apenas para simplificar o código.
- Não altere diretamente a branch `main`, não faça merge de PRs e não force atualizações de branches.
- Não marque testes locais, Windows ou integrações reais como aprovados se só foram executados testes simulados/CI.
- Prefira alterações pequenas, testáveis e documentadas.

## Validação

- API: `python -m pytest -v` em `apps/api`.
- Compilação: `python -m compileall` nos conectores Python.
- JavaScript: `node --check apps/web/assets/acc-real-tasks.js`, quando Node estiver disponível.
- Toda nova rota privada deve ter teste de autenticação.
- Toda nova funcionalidade de persistência deve ter testes de criação, atualização e filtros relevantes.
- Testes devem usar dados isolados e nunca depender de credenciais reais.

## Critério de conclusão

Uma tarefa só está concluída quando o código, os testes, a documentação e a CI correspondentes estiverem atualizados. Informe claramente qualquer validação que ainda dependa de uma máquina ou host real.
