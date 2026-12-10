---
name: acc-development
description: Desenvolver e manter o Agent Control Center com arquitetura local-first, conectores independentes de fornecedor, segurança, testes e documentação.
---

# ACC Development Skill

Use esta skill em qualquer tarefa de implementação, revisão ou planejamento técnico do Agent Control Center.

## Contexto do produto

O ACC é uma camada local de visibilidade e governança para agentes de IA. Seu valor está em reunir sessões, atividade, decisões de permissão, auditoria e utilização sem exigir um provedor específico.

O projeto já possui:
- API FastAPI e banco SQLite;
- painel web estático;
- eventos, agentes, heartbeat e políticas;
- aprovações humanas e fila de tarefas;
- Executor Windows com catálogo fixo de ações;
- gateway MCP e SDK Python;
- testes automatizados e GitHub Actions.

Não reconstrua esses componentes sem necessidade.

## Princípios de arquitetura

1. **Provider-agnostic:** use um identificador de provedor e contratos comuns. Um conector é opcional; o Core não deve depender de um host específico.
2. **Local-first:** não exija contas externas, serviços pagos ou processamento em nuvem.
3. **Observabilidade honesta:** se o dado vem de um evento enviado voluntariamente pelo agente, marque-o como informado pelo agente. Não o apresente como telemetria completa.
4. **Segurança por fronteiras:** só considere uma ação bloqueada quando o ACC estiver no caminho confiável de autorização/execução. Aprovação no dashboard, isoladamente, não bloqueia ferramentas de um host externo.
5. **Minimização de dados:** prefira nomes de projeto e identificadores de sessão. Não colete conteúdo de prompts, arquivos, segredos ou caminhos absolutos por padrão.
6. **Extensibilidade:** novos hosts devem implementar o contrato existente ou um adaptador fino, sem alterar a lógica central.
7. **Compatibilidade:** adicione tabelas e campos com migrações compatíveis; não quebre bancos existentes.

## Contrato de integração

Um conector deve, quando suportado pelo host:
- identificar o provedor e a sessão;
- fornecer um identificador estável da sessão;
- enviar início, atividade e encerramento;
- informar nome do projeto e modelo apenas quando disponíveis;
- enviar contadores cumulativos de utilização somente quando a fonte os fornecer;
- identificar a origem e as limitações dos dados;
- evitar conteúdo sensível.

Não presuma que todo host oferece descoberta automática, hooks, eventos de autorização ou contadores de custo.

## Regras de implementação

- Siga os padrões atuais de FastAPI, Pydantic e SQLAlchemy.
- Proteja todas as rotas privadas com `verify_api_key` por meio do padrão já usado no `main.py`.
- Valide limites, identificadores, enumerações e valores não negativos na entrada.
- Use upsert idempotente para atualizações de sessão.
- Não aceite SQL, comandos de shell, scripts ou argumentos arbitrários vindos de conectores.
- Não confie em campos como `auto_approve` enviados por um agente como prova de segurança.
- Mantenha respostas serializáveis e estáveis.
- Acrescente testes para autenticação, persistência, idempotência, filtros e casos inválidos.

## Interface e experiência

- A interface deve diferenciar dado real, dado informado pelo agente e dado de demonstração.
- Estados vazios, erro, carregamento e falta de suporte do provedor precisam ser explícitos.
- Não use números inventados como se fossem dados reais.
- Não exija login manual em testes automatizados de interface: use uma sessão de teste isolada e credenciais fictícias.

## Testes e entrega

Antes de concluir:
1. Execute a suíte de testes da API.
2. Compile os conectores Python.
3. Verifique o JavaScript alterado.
4. Atualize a documentação e exemplos.
5. Confira a CI e informe exatamente o que foi executado.
6. Separe validação automatizada de validação local/Windows/host real.

Nunca faça merge em `main` sem autorização explícita.
