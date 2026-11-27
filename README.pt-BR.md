# AI test case study

[English](README.md)

Um estudo de caso sobre usar uma IA para rascunhar casos de teste manuais a partir de histórias de usuário: **ancorados na documentação do produto, validados e medidos**. Roda sobre o ShopDemo, uma loja online fictícia, para que qualquer pessoa possa reproduzir e adaptar ao próprio time.

![demo](docs/demo.gif)

## O problema

Escrever casos de teste a partir de uma história é lento, e o resultado depende de quem escreve. As regras de negócio que um bom caso precisa (mensagens exatas, limites, preços) estão espalhadas pela documentação do produto, não na história. Pedir casos de teste a um chatbot é rápido, mas ele preenche essas lacunas com invenções plausíveis, e ninguém sabe dizer se o resultado é bom.

## A abordagem

Três ideias, cada uma vira um passo do fluxo:

1. **Ancorar cada critério na documentação.** Cada critério de aceitação dispara a própria busca na wiki do produto. O modelo recebe a história e os trechos encontrados, e cada caso cita as seções da wiki em que se baseia (`coupons#applying-a-coupon`), então quem revisa confere em segundos.
2. **Validar o que volta.** A resposta precisa seguir um formato definido, usar só critérios que existem na história e ter `Given`, `When` e `Then`. Se não tiver, o modelo ganha uma nova tentativa com o erro exato.
3. **Medir em vez de achar.** Cinco histórias com gabarito (as seções da wiki e os fatos que uma boa suíte deve conter) dão nota a cada prompt e modelo com métricas determinísticas. Uma mudança no prompt só fica se os números disserem que melhorou.

```mermaid
flowchart LR
    S["História de usuário<br/>(Markdown)"] --> R[Busca na wiki<br/>uma por critério]
    W[("Wiki do produto")] -->|"ingest: um trecho por seção,<br/>embeddings locais + Qdrant"| R
    R --> P["Prompt<br/>história + critérios + trechos"]
    P --> L{{"IA<br/>mock / Claude / GPT / Gemini"}}
    L --> V{"Casos válidos?<br/>formato + critérios conhecidos<br/>+ Given/When/Then"}
    V -->|"não: nova tentativa com o erro"| L
    V -->|sim| O["Casos em Gherkin com fontes<br/>JSON / Markdown / CSV"]
    V -->|sim| M["Métricas vs. gabarito"]
    G[("5 histórias + gabarito")] --> M
    M --> RP[Relatório em Markdown]
```

## Resultados

Duas versões de prompt, um modelo simulado como piso e o Gemini 3.5 Flash (cota gratuita), 27/11/2026, 20 de 20 execuções concluídas. Relatório completo: [`evals/report.md`](evals/report.md). O gabarito é um rascunho que ainda não foi revisado.

| Prompt | Modelo | Histórias avaliadas | Critérios cobertos | Fontes esperadas | Fatos esperados | Duplicados | Casos |
|---|---|---|---|---|---|---|---|
| v1 | mock | 5 / 5 | 100% | 67% | 15% | 0% | 30 |
| v1 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 95% | 0% | 35 |
| v2 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 100% | 4% | 51 |

- O mock só repete os critérios, então encontra 15% dos fatos esperados. Um modelo real ancorado na wiki encontra de 95% a 100%.
- Todas as execuções geraram casos válidos na primeira tentativa, e toda fonte citada existe na wiki.
- O v2 encontrou todos os fatos esperados e escreveu mais casos (51 contra 35), ao custo de alguns quase duplicados (22% em uma história). Sem as métricas, "o v2 escreve mais casos" pareceria só uma vantagem.

## Lições para times de QA

O que este estudo ensinou, de um jeito que dá para aplicar com qualquer ferramenta:

- **Busque por critério, com o título da história.** Cada critério depende de uma regra própria, então cada um tem a sua busca. O critério sozinho é vago demais ("mostra uma mensagem de erro" combina com quase qualquer página), por isso o título da história vai junto.
- **Faça a IA citar as fontes.** Um caso que diz de onde vem o resultado esperado se revisa em segundos. Um caso sem fonte precisa ser conferido contra a documentação inteira.
- **Tire os números das histórias de teste.** As histórias da avaliação dizem "dentro do prazo permitido", não "em até 30 dias". Isso obriga o modelo a encontrar a regra e mostra se a busca funciona.
- **Comece com um gabarito pequeno.** Cinco histórias, cada uma com as seções e os fatos que uma boa suíte deve conter, bastaram para comparar dois prompts. Métricas determinísticas são baratas, repetíveis e rodam no CI sem chave de API.
- **Meça o piso.** Um modelo falso que só repete os critérios mostra quanto da nota vem da IA e quanto vem de graça.
- **Métrica não substitui quem revisa.** Em uma execução, o modelo esperou que o imposto continuasse igual depois de um desconto. A regra do imposto fica em outra página da wiki, a busca não a trouxe e nenhuma métrica apontou o erro. A IA rascunha; a QA decide.

## Experimente

Precisa do [uv](https://docs.astral.sh/uv/). Sem chave de API: o modelo simulado roda o fluxo inteiro.

```bash
uv sync
uv run ai-test-case-study ingest
uv run ai-test-case-study generate tests/fixtures/story.md --format md
```

O primeiro `ingest` baixa o modelo de embeddings (cerca de 70 MB) uma única vez.

**Um modelo real:** copie `.env.example` para `.env`, preencha o provedor que você usa e passe `--model`, por exemplo `gemini/gemini-3.5-flash` (o Gemini tem cota gratuita) ou `anthropic/claude-opus-5-5`. `--lang pt` escreve os casos em português. Limites de uso e quedas temporárias (HTTP 429/5xx) são repetidos com espera crescente.

```bash
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --lang pt --format csv --out casos.csv
```

**Seu próprio produto:** aponte `ingest --wiki` para uma pasta de páginas em Markdown e escreva a história no mesmo formato de [`tests/fixtures/story.md`](tests/fixtures/story.md) (os itens sob "Acceptance Criteria" viram os critérios).

## Avaliação

```bash
uv run ai-test-case-study evaluate --prompt v1 v2 --models mock gemini/gemini-3.5-flash --out evals/report.md
```

As cinco histórias em [`evals/stories/`](evals/stories/) cobrem cupons, login, frete, devoluções e carrinho.

| Métrica | O que mede |
|---|---|
| Formato válido | A resposta virou casos de teste válidos (com no máximo uma nova tentativa) |
| Válido na 1ª tentativa | Não precisou de nova tentativa |
| Critérios cobertos | Parte dos critérios de aceitação com pelo menos um caso |
| Fontes rastreáveis | Parte dos casos cujas fontes citadas existem na wiki |
| Fontes esperadas | Seções do gabarito de fato citadas em cada critério |
| Fatos esperados | Fatos do gabarito (mensagens exatas, limites, preços) encontrados nos títulos e no Gherkin |
| Duplicados | Casos que repetem um caso anterior quase palavra por palavra (menor é melhor) |

A mesma saída sempre recebe a mesma nota. Erros de API (queda, cota) aparecem à parte e ficam fora das médias, para que uma rede instável não pareça um modelo ruim.

## Decisões de projeto

- **Métricas determinísticas primeiro.** Uma IA juíza é opcional, não a base: custa dinheiro, muda entre execuções e precisa da própria avaliação.
- **Sem LiteLLM.** O pacote no PyPI foi comprometido duas vezes em 2026 com código que rouba credenciais. O Claude é chamado pela Messages API, e GPT e Gemini pelo formato chat completions, todos com `httpx`.
- **Tudo local, menos a IA:** embeddings com fastembed, Qdrant em modo local, sem servidor.
- **Simulado por padrão.** O fluxo e a avaliação são testados no CI sem chaves e sem rede.
- **Atalhos conhecidos estão marcados no código** com comentários `shortcut:`.

## Estrutura

```
src/ai_test_case_study/          leitura da história, índice da wiki, geração, clientes de IA, exportação, avaliação, CLI
src/ai_test_case_study/prompts/  versões do prompt (v1, v2)
wiki/                            wiki do ShopDemo (8 páginas)
evals/stories/                   histórias da avaliação + gabarito
tests/                           pytest (sem rede; embedder e APIs falsos)
```

Testes: `uv run pytest`. O CI roda a cada push.

## Licença

MIT. O ShopDemo e sua wiki são fictícios.
