# Checklist de validação no Windows

Esta etapa é para validar o funcionamento real no computador. Não é necessário instalar os três runtimes para abrir o painel: os que não estiverem instalados devem aparecer como não encontrados.

## 1. Atualizar a branch de trabalho

Na pasta do repositório:

```powershell
git fetch origin
git switch feat/cosmos-free-first
git pull origin feat/cosmos-free-first
```

Não faça merge em main nesta etapa.

## 2. Abrir o COSMOS

```powershell
.\start.ps1
```

Entre no painel com a chave local que já está configurada em apps/api/.env.

## 3. Validar a tela de modelos locais

1. Abra **Integrações → Modelos locais**.
2. Confirme que aparecem Ollama, LM Studio e llama.cpp server.
3. Se nenhum estiver instalado ou iniciado, os três devem aparecer como **NÃO ENCONTRADO**. Isso é um estado esperado, não um erro do COSMOS.
4. Clique em **Atualizar** e confirme que a tela termina a consulta sem travar.
5. Navegue para Visão geral, Sessões e Orquestradores e confirme que as telas anteriores continuam abrindo.

## 4. Validar Ollama (opcional)

1. Instale Ollama pelo site oficial: https://ollama.com/
2. Baixe um modelo pequeno e quantizado compatível com o hardware do computador.
3. Confirme que o serviço Ollama está ativo.
4. Volte à página Modelos locais e clique em **Atualizar**.
5. Confirme que o Ollama aparece conectado e que o modelo está listado.
6. Inicie o modelo pelo próprio Ollama e atualize novamente; quando a API informar o modelo carregado, ele deve aparecer na seção **CARREGADOS NA MEMÓRIA**.

O COSMOS não inicia o modelo nem envia prompts nesta versão.

## 5. O que enviar se algo falhar

- Captura de tela da página Modelos locais.
- Texto de erro que aparecer no terminal do COSMOS.
- Se o problema for Ollama, resultado de abrir http://127.0.0.1:11434/api/tags no navegador.
- Se o problema for login ou navegação, diga em qual etapa aconteceu.

Não envie sua chave ACC_API_KEY, arquivos .env, prompts privados ou conteúdo de projetos.
