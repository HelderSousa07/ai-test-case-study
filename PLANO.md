# Plano: ai-test-case-study (portfólio AI QA)

Estudo de caso de uma melhoria de processo de QA com IA: gerar casos de teste a partir de histórias de usuário, ancorados na wiki de um produto fictício (ShopDemo), e medir a qualidade com avaliações (evals). Serve de portfólio e de material para outras QAs se inspirarem.

## Regras
- Seguir o Ponytail: mínimo de código que resolve o problema inteiro.
- Nunca cortar: validação da saída do LLM (Pydantic + 1 nova tentativa), segurança, nada que foi pedido.
- Atalho com limite conhecido leva o comentário `shortcut: <limite>, <quando melhorar>`.
- Cada mudança termina com testes passando e um commit. Explicar as decisões em linguagem simples.
- Nada de empresa real. Nenhum segredo no repositório.
- É um estudo de caso, não um produto: sem interface web e sem integração com ferramentas de gestão de testes ou de issues.

## Decisões
- Python 3.11+, uv, pytest, Pydantic, argparse (stdlib) para a CLI.
- Qdrant em modo local (`QdrantClient(path=...)`), sem servidor.
- Embeddings locais com fastembed. Nos testes, um embedder falso determinístico.
- LLM por HTTP direto (httpx): Claude pela Messages API, GPT e Gemini pelo formato chat completions. Sem LiteLLM: o pacote foi comprometido duas vezes em 2026 (mar e out) com malware que rouba chaves. Modo mock = função que devolve JSON fixo (roda sem chave).
- Entrada: história em Markdown. Saída: Gherkin em JSON, Markdown ou CSV.
- Wiki e casos de teste em inglês, com opção de gerar em português.
- Cobertura no eval: determinística (cada caso declara o critério coberto). LLM-juiz é opcional.
- Gabarito dos evals: o agente rascunha, o Helder revisa.
- Repositório público no GitHub, licença MIT.

## Próximos passos
- Revisar o gabarito das 5 histórias (`"reviewed": true`).
- Unir casos quase duplicados (o v2 gera 4% em média, 22% no SHOP-31).
