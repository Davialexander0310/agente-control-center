# Roadmap do COSMOS

Este roadmap segue a direção gratuita, local-first e independente de fornecedor. Recursos que dependem de uma ferramenta externa só serão considerados concluídos depois de observados em um ambiente real.

## Base já existente no repositório

- [x] Identidade visual COSMOS e catálogo de orquestradores como identidade de produto.
- [x] API autenticada, sessão web e armazenamento SQLite.
- [x] Contrato de sessões independente de fornecedor.
- [x] Linha do tempo de eventos associáveis a sessões.
- [x] SDK Python e gateway MCP opcionais.
- [x] Conector opcional de hooks do Cursor.
- [x] Fila supervisionada de tarefas e executor Windows com catálogo limitado.
- [x] Descoberta somente leitura de Ollama, LM Studio e llama.cpp server em loopback.
- [x] Página de inventário de modelos locais no painel.
- [x] Diretriz de produto gratuita e documentação de privacidade.

## Próximas etapas

1. **Validar no computador do usuário:** abrir o painel, confirmar a navegação de modelos locais e verificar runtimes instalados.
2. **Melhorar a instalação:** tornar a instalação do núcleo e das integrações reproduzível sem Docker e sem serviços pagos.
3. **Aumentar cobertura de hosts gratuitos:** adicionar conectores somente quando houver APIs, hooks ou protocolos públicos que permitam observar sessões reais.
4. **Confiabilidade de sessão:** expiração de sessões, deduplicação de eventos, origem dos dados e estados de desconexão.
5. **Histórico e notificações:** filtros, busca, exportação e alertas para sessões que precisam de atenção.
6. **Uso e desempenho:** mostrar tokens e memória somente quando a fonte realmente disponibilizar os valores.
7. **Governança por integração:** conectar aprovações aos pontos oficiais de autorização dos hosts; não prometer bloqueio genérico.
8. **Distribuição:** documentação para instalação, atualização, backup e remoção.

## Critérios obrigatórios

- O uso central não exige pagamento, chave de API paga ou conta em serviço comercial.
- Toda integração remota gratuita deve documentar limites e requisitos de conta.
- Nenhum custo, token ou atividade pode ser inventado para preencher a interface.
- A tela deve diferenciar runtime, modelo, sessão, evento reportado e execução observada.
- Integrações locais consultam apenas loopback por padrão.
- O COSMOS não deve executar comandos arbitrários nem contornar controles do host.

## Ainda depende de validação real

- Confirmar os três endpoints locais em instalações reais de Ollama, LM Studio e llama.cpp server.
- Confirmar a compatibilidade do conector Cursor Hooks com a versão instalada pelo usuário.
- Conectar pelo menos um host gratuito via MCP e verificar registro, heartbeat, sessão e eventos.
- Medir o consumo de CPU/RAM do COSMOS no notebook de desenvolvimento.
- Confirmar o fluxo de instalação e inicialização em Windows limpo.
