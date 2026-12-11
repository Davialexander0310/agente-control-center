# COSMOS — direção do produto

## Posicionamento

**COSMOS é uma central local-first para observar e organizar agentes de IA, com foco em ferramentas gratuitas e execução local.** O núcleo não depende de um modelo, fornecedor, assinatura ou API paga.

O COSMOS não é, nesta fase, um orquestrador autônomo. Ele reúne sinais que os hosts realmente disponibilizam, apresenta sessões e atividades reportadas e distingue claramente inventário de modelos, atividade reportada e execução observada.

## Regra de custo zero

- Nenhuma funcionalidade central exige assinatura ou chave de API paga.
- Priorizar modelos executados localmente, como Ollama, LM Studio e servidores compatíveis com a API OpenAI.
- Integrações remotas só entram quando existe uma modalidade gratuita utilizável, com seus limites documentados.
- O COSMOS não deve exigir que o usuário forneça uma chave de cobrança para funcionar.
- Um host gratuito pode ter limites de uso, hardware ou disponibilidade. O COSMOS não promete uso ilimitado.
- Não enviar prompts, arquivos ou transcrições para o COSMOS por padrão.

## Problema

Quem utiliza diferentes ferramentas de IA perde visibilidade sobre quais agentes estão ativos, em que projetos trabalham, quais atividades foram reportadas e quais decisões foram registradas. O COSMOS deve oferecer uma visão local unificada sem obrigar o usuário a trocar de agente.

## Pilares

1. **Descoberta local:** identificar runtimes e modelos disponíveis no computador.
2. **Observabilidade:** registrar sessões, estados e atividades fornecidos por conectores.
3. **Histórico e transparência:** preservar eventos e mostrar sua origem e nível de confiança.
4. **Governança:** registrar pedidos de aprovação e integrar controles somente quando o host oferecer um ponto real de autorização.
5. **Privacidade:** armazenar localmente e minimizar os dados coletados.

## Tipos de informação

A interface deve distinguir explicitamente:
- **Runtime detectado:** serviço local respondeu a uma consulta de saúde/inventário.
- **Modelo disponível:** runtime anunciou um modelo instalado ou servido.
- **Modelo carregado:** runtime informou que o modelo está na memória.
- **Sessão reportada:** conector ou host enviou metadados de uma sessão.
- **Atividade reportada:** conector ou agente enviou um evento.
- **Execução observada:** integração confiável observou diretamente uma execução.
- **Aprovação registrada:** o operador tomou uma decisão no COSMOS.

Um runtime local ativo não prova que exista um agente ativo. Um modelo listado não prova que esteja carregado. Um evento reportado não prova que todas as ações foram observadas.

## Integrações gratuitas iniciais

- **Ollama:** descoberta de modelos instalados e modelos carregados pela API local.
- **LM Studio:** descoberta de modelos anunciados pelo endpoint local compatível com OpenAI.
- **llama.cpp server:** descoberta de modelos anunciados pelo endpoint local compatível com OpenAI.
- **MCP:** caminho genérico para hosts gratuitos que suportem o protocolo.
- **Cursor Hooks:** conector opcional; não é requisito do COSMOS e não pressupõe plano pago.

As integrações de runtime local são somente leitura. Não enviam prompts, não iniciam inferência e não controlam modelos.

## Fora do escopo imediato

- Orquestração multiagente autônoma.
- Execução arbitrária de comandos no computador.
- Aplicativo móvel nativo.
- Dependência de Claude Code, Cursor pago, Codex pago, API paga ou assinatura.
- Bloqueio universal de ações em hosts sem mecanismo confiável de autorização.
- Cálculo de custo quando a fonte não fornece uso e tabela de preços aplicável.

## Sequência de evolução

1. Descoberta de runtimes locais gratuitos.
2. Sessões reais por conectores e MCP.
3. Linha do tempo com origem e confiabilidade.
4. Instalação simples e documentação de integrações gratuitas.
5. Métricas de uso somente quando fornecidas pela fonte.
6. Permissões por integração, sem prometer bloqueio inexistente.
