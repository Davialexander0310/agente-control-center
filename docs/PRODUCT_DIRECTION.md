# Direção do produto ACC

## Posicionamento

**ACC — AI Agent Control Center** é uma camada local e independente de fornecedor para acompanhar sessões de agentes de IA, registrar atividades e apoiar decisões de governança.

O ACC não exige Claude Code, Cursor, Codex, Gemini ou qualquer outro produto específico. Hosts compatíveis podem se conectar por MCP; outros podem usar HTTP ou um conector dedicado.

## Problema que queremos resolver

Quem utiliza diferentes agentes e ferramentas perde visibilidade sobre:
- quais sessões estão em execução;
- em quais projetos estão trabalhando;
- quais atividades foram reportadas;
- quais decisões de aprovação foram tomadas;
- quanto uso foi reportado por sessão, quando a fonte disponibiliza essa informação.

A proposta é oferecer uma visão local unificada, histórico e políticas claras, sem obrigar o usuário a migrar de agente.

## Três pilares

1. **Visibilidade:** sessões, projetos, estado e atividade.
2. **Governança e auditoria:** políticas, pedidos de aprovação e histórico das decisões.
3. **Utilização:** métricas de tokens e estimativas, sempre identificando a origem e a incerteza dos dados.

## Limites de segurança e confiança

O ACC deve distinguir:
- atividade observada por um mecanismo do host;
- atividade reportada voluntariamente pelo agente;
- atividade executada por um conector controlado pelo ACC;
- decisão de aprovação registrada no ACC.

Receber um evento não prova que o agente reportou todas as ações. Uma decisão de aprovação no ACC não impede, por si só, que um host externo execute uma ação por outro caminho. Bloqueio efetivo exige integração com um ponto confiável de autorização ou execução.

## Estratégia de integração

- Manter MCP como um caminho de integração genérico, não como requisito universal.
- Manter HTTP e SDK como alternativas.
- Definir um contrato comum de sessão e atividade.
- Implementar conectores por capacidade comprovada, sem presumir que todos os hosts oferecem os mesmos eventos.
- Permitir que o ACC funcione vazio, sem agente instalado, com estados vazios claros e documentação para conectar ferramentas.

## Fora do foco imediato

- Orquestração multiagente autônoma.
- Execução arbitrária de comandos no computador.
- Aplicativo móvel nativo.
- Integrações específicas para todos os provedores ao mesmo tempo.
- Promessas de bloqueio universal de ações.

## Sequência de evolução

1. Contrato comum e armazenamento de sessões.
2. Interface para visualizar sessões reais e sua origem.
3. Linha do tempo de atividades com nível de confiança.
4. Políticas e aprovações conectadas a mecanismos de autorização reais.
5. Utilização e estimativas por sessão.
6. Novos conectores conforme suporte e demanda.
