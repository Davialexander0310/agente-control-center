# Integrações locais gratuitas

O COSMOS pode consultar runtimes de modelos locais sem assinatura, chave de API ou envio de prompts. A página **Integrações → Modelos locais** verifica três endpoints conhecidos, somente em loopback:

| Runtime | Endereço consultado | Informação |
|---|---|---|
| Ollama | http://127.0.0.1:11434 | Modelos instalados e modelos carregados |
| LM Studio | http://127.0.0.1:1234 | Modelos anunciados pelo servidor local |
| llama.cpp server | http://127.0.0.1:8080 | Modelos anunciados pelo servidor local |

## Ollama

1. Instale o Ollama pelo site oficial: https://ollama.com/
2. Baixe um modelo que caiba no hardware disponível.
3. Inicie o Ollama. O serviço local normalmente responde na porta 11434.
4. Abra o COSMOS e acesse **Integrações → Modelos locais**.
5. Clique em **Atualizar**.

O COSMOS consulta os endpoints GET /api/tags e GET /api/ps. Não envia prompts, não inicia modelos e não altera configurações do Ollama.

## LM Studio

1. Instale o LM Studio pelo site oficial: https://lmstudio.ai/
2. Baixe um modelo compatível com seu computador.
3. Inicie o servidor local compatível com OpenAI na porta padrão 1234.
4. Atualize a página de modelos locais do COSMOS.

A API /v1/models informa os identificadores anunciados pelo servidor. Ela não garante que o modelo esteja carregado ou pronto para inferência.

## llama.cpp server

Inicie um servidor local com a API compatível com OpenAI na porta padrão 8080. O COSMOS consulta apenas /v1/models.

## Privacidade e limites

- Todas as consultas são feitas para 127.0.0.1; o COSMOS não consulta hosts remotos.
- Redirecionamentos HTTP são recusados.
- Nenhum prompt, transcrição, caminho de arquivo ou saída de modelo é enviado.
- A consulta tem timeout curto e limite de tamanho de resposta.
- Modelos disponíveis e modelos carregados são informações diferentes.
- Inventário de modelos não representa uma sessão de agente.
- Tokens, memória de GPU e custos só são exibidos quando a fonte fornece os dados correspondentes.
- Modelos locais não têm custo por chamada, mas podem exigir espaço em disco, memória e processamento do computador.
