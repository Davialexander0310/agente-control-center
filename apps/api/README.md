# Agent Control Center (ACC) — API

## Segurança e acesso

A API usa uma chave configurada pelo operador. O painel não recebe essa chave em cada chamada: após o login, o servidor cria uma sessão temporária em cookie HttpOnly, SameSite=Strict e, quando servido por HTTPS, Secure.

- Configure ACC_API_KEY em apps/api/.env.
- Abra o painel em http://localhost:8000 e informe a chave na tela de acesso.
- Agentes e integrações devem enviar X-API-Key em cada requisição.
- A sessão do painel expira após 8 horas.
- O endpoint /health permanece público para verificação de disponibilidade.
- O WebSocket /ws exige a sessão autenticada do navegador.

Não coloque a chave em arquivos JavaScript, URLs, repositórios ou mensagens públicas. Em redes não confiáveis, use HTTPS; HTTP na rede local não protege o tráfego contra interceptação.

## Executar no Windows

Na raiz do repositório, execute:

```powershell
.\start.ps1
```

O script cria uma chave aleatória se encontrar o valor de exemplo, grava-a em apps/api/.env e inicia o servidor.

## Executar manualmente

```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Enviar eventos de um agente

Configure ACC_API_KEY no ambiente do agente com a mesma chave definida no servidor. O SDK Python também aceita api_key explicitamente no construtor.

As rotas de agentes, eventos, aprovações e políticas exigem autenticação. A chave não deve ser embutida em código-fonte distribuído.

## Descoberta de modelos locais

O endpoint autenticado GET /api/v1/integrations/local-models consulta somente serviços no endereço 127.0.0.1:

- Ollama: porta 11434, endpoints /api/tags e /api/ps.
- LM Studio: porta 1234, endpoint /v1/models.
- llama.cpp server: porta 8080, endpoint /v1/models.

A consulta é somente leitura. O backend não envia prompts, não inicia inferência e não altera os runtimes. Os timeouts são curtos, respostas acima de 1 MB são descartadas e redirecionamentos HTTP não são seguidos. Um runtime detectado ou modelo listado não representa uma sessão de agente. Tokens e custos não são estimados quando a fonte não fornece dados.
