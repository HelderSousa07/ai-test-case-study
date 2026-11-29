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
- Parte 2: refazer `evaluate-bugs` no Gemini quando a cota gratuita renovar (5 dos 8 relatos com bug-v1 deram HTTP 429 em 2026-11-28).
- Parte 2: gravar o GIF do comando `bug` (roteiro na conversa) e colocar no README.

## Parte 2: do relato do QA ao bug estruturado

### Ideia
O QA escreve o bug com as próprias palavras, sem padrão nenhum: o que fez, o que aconteceu, os logs. O agente junta esse relato com a história ligada ao bug e com o caso de teste que falhou, e devolve o bug nos campos que o Jira pede. O QA revisa e edita antes de abrir. É o passo seguinte da parte 1: história → casos de teste → caso falha → bug.

No trabalho o bug aprovado é criado direto no Jira, ligado à task, e o caso falha no Zephyr. Aqui isso fica de fora (regra do estudo de caso). A saída é um arquivo que o QA revisa.

### Pergunta que a avaliação responde
Quanto o contexto (história + caso que falhou) melhora o bug em relação a só colar o relato num chat? É a mesma comparação da parte 1 (sem wiki vs com wiki), agora para bugs. E, principalmente: o modelo inventa coisa que o QA não disse?

### Entrada
Um arquivo Markdown por relato:
- `Story: SHOP-12` na primeira linha (a história, lida de `evals/stories/` ou do caminho dado).
- O texto livre do QA, do jeito que ele escreveria, com logs colados.
- Opcional: `## Failed test case` com o Scenario em Gherkin.
- Opcional: `## Attachments` com os nomes dos arquivos (só os nomes, sem ler imagens).

### Saída (`BugReport` em `models.py`, validado com Pydantic + 1 nova tentativa)
- `title`
- `description`
- `environment`: só o que o QA informou; se não informou, "Not informed" (nunca inventar navegador ou versão).
- `steps`: lista com pelo menos 1 passo.
- `expected_result`: vem do critério de aceite ou do caso que falhou.
- `actual_result`: o que o QA viu, com mensagens e logs exatos.
- `criterion_id`: o critério de aceite violado, ou `null` se o bug não cai em nenhum. Precisa existir na história (mesma checagem de `parse_output`).
- `attachments`: os nomes vindos da entrada, repassados sem mudança.

Exportar em JSON e Markdown, reaproveitando `export.py`. A revisão do QA é editar esse arquivo.

### Prompts
- `bug-v1.md`: relato + história + caso que falhou.
- `bug-note-only.md`: só o relato (linha de base, o QA colando num chat).

### Avaliação (determinística, como na parte 1)
Relatos em `evals/bugs/<ID>.md`, cada um com `<ID>.gold.json`: o critério esperado, os fatos que devem estar no resultado esperado e os fatos do relato que não podem se perder (mensagem de erro, código, valor). O gabarito é rascunhado pelo agente e revisado pelo Helder (`"reviewed": true`).

Métricas:
- Formato válido e válido na 1ª tentativa.
- Critério certo: `criterion_id` igual ao do gabarito.
- Resultado esperado: fatos do gabarito presentes em `expected_result`.
- Nada perdido: fatos do relato presentes em `actual_result` ou nos passos.
- Valores inventados: números e textos entre aspas da saída que não aparecem em nenhuma entrada (relato, história, caso). Quanto menor, melhor. É a métrica principal do post.
- Ambiente inventado: `environment` com algo que o relato não tem.

Conjunto: uns 8 relatos sobre as 5 histórias, de propósito bagunçados (fora de ordem, com log no meio, um em português). Pelo menos 1 sem critério correspondente (espera `null`) e 1 sem ambiente informado.

Comando: `evaluate-bugs --prompt bug-note-only bug-v1 --models mock gemini/... --out evals/bug-report.md`. Modelos: mock, Gemini e gpt-oss no Groq, os mesmos da parte 1.

### Código (o menor possível)
- `models.py`: `BugReport`.
- `bug.py`: ler o relato, montar o prompt, validar a saída, mock LLM.
- `generate.py`: `_ask` passa a receber a função de validação, para bug e casos de teste usarem a mesma nova tentativa.
- `evaluate.py`: suíte e métricas dos bugs, mesmo formato de relatório.
- `cli.py`: comandos `bug <relato.md>` e `evaluate-bugs`.
- Testes com o mock e com saídas inválidas (critério inexistente, passos vazios, JSON quebrado).

### Ordem (um commit por passo, testes passando)
1. `BugReport`, leitura do relato e testes.
2. Prompt, validação com nova tentativa, mock e comando `bug`.
3. 8 relatos + gabarito em rascunho. **Pausa para o Helder revisar.**
4. `evaluate-bugs` e relatório com mock.
5. Rodar no Gemini e no Groq, atualizar README e GIF.

### Fora de escopo
- Criar no Jira, ligar à task, falhar o caso no Zephyr.
- Ler imagens dos anexos.
- Severidade e prioridade: são decisão do QA, não do relato. O modelo só chutaria.
- Detectar bug duplicado.
- Busca na wiki para bugs: o caso que falhou já traz os fatos da wiki. Volta só se a avaliação mostrar resultado esperado errado sem ela.
- Renomear o repositório: o nome fica `ai-test-case-study` e o README apresenta a parte 2.
