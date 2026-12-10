# Roadmap do ACC

Este roadmap acompanha a direção local-first e independente de fornecedor. Os itens concluídos nesta branch ainda dependem da integração/merge da PR para fazerem parte da branch-base.

## Entregue nesta etapa

- [x] Direção do produto e limites de confiança documentados.
- [x] Skill de desenvolvimento e instruções do repositório.
- [x] Contrato comum de sessões independente de fornecedor.
- [x] Persistência SQLite e API autenticada para registrar, atualizar e consultar sessões.
- [x] Métricas cumulativas de tokens opcionais, sem estimar cobranças automaticamente.
- [x] Integração do contrato no Python SDK.
- [x] Ferramenta MCP opcional para reportar sessões.
- [x] Área de sessões no painel com filtros e estado vazio.
- [x] Testes automatizados de API, SDK e navegador.
- [x] Associação opcional e validada de eventos a sessões, com linha do tempo cronológica na API e no painel.
- [x] CI separada para testes de API/SDK e browser.

## Próxima etapa

1. **Conector Cursor Hooks (primeiro host):** implementado nesta branch com eventos de início/fim de conversa, atividade/falha de ferramenta e instalador Windows que preserva hooks existentes. A validação final ainda depende de executar o instalador e observar uma sessão real no Cursor Desktop.
2. **Descoberta e atualização de sessões:** automatizar o envio de início, atividade e encerramento usando os mecanismos que o host realmente oferece.
3. **Auditoria mais completa:** identificar a origem e o nível de confiança de cada evento, sem confundir relatos do agente com observação direta.
4. **Qualidade e confiança dos dados:** diferenciar observação direta, evento reportado pelo agente e dados indisponíveis.
5. **Uso por sessão:** armazenar contadores somente quando a fonte os fornece e documentar a origem.
6. **Estimativas de custo:** usar preços e regras por provedor, separar API de planos por assinatura e indicar claramente estimativas.
7. **Políticas de permissão:** integrar primeiro com mecanismos oficiais de autorização do host. Só anunciar bloqueio quando o ACC estiver em um ponto confiável de controle.

## Fora do foco por enquanto

- Orquestração multiagente autônoma.
- Execução arbitrária de comandos no PC.
- Aplicativo móvel nativo.
- Conectores específicos para todos os provedores ao mesmo tempo.
- Bloqueio universal de ações em hosts que não oferecem pontos confiáveis de autorização.

## Validação que ainda depende de host real

- Instalar o conector no Cursor Desktop do usuário e verificar agente, sessão e linha do tempo com eventos reais.

- Configurar um host MCP real e confirmar descoberta das ferramentas.
- Confirmar se o host reporta sessões automaticamente ou exige chamadas explícitas do agente.
- Confirmar disponibilidade e semântica dos metadados de uso.
- Validar qualquer integração de autorização antes de anunciar controle preventivo.
