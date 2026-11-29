# AI test case study

[English](README.md)

Muitas QAs já pedem casos de teste a uma IA: colam a história de usuário, escrevem um bom prompt e recebem o Gherkin de volta. Os casos parecem bons, mas são **genéricos**. A história diz *o que* deve acontecer, não as regras do produto que tornam um caso útil (mensagens exatas, limites, preços, exceções), então o modelo preenche essas lacunas com palpites.

Este estudo de caso mede o que muda quando a história é **cruzada com a documentação do produto** (RAG: cada critério de aceitação busca na wiki antes). Roda sobre o ShopDemo, uma loja online fictícia, para que qualquer pessoa possa reproduzir e adaptar ao próprio time. A IA rascunha; uma QA ainda revisa cada caso antes de ele ser usado.

A [parte 2](#parte-2-do-relato-da-qa-ao-bug-estruturado) dá o passo seguinte: quando um caso falha, transforma o relato livre da QA num bug estruturado, ligado ao critério que ele quebra.

![demo](docs/demo.gif)

## O problema: casos genéricos

Mesma história, mesmo modelo (Gemini 3.5 Flash), mesmo critério: *"Only one coupon can be applied per order."* (só um cupom por pedido).

**Só a história (um bom prompt, sem documentação):**

```gherkin
Scenario: Second coupon code is rejected when one is already applied
Given the shopper has items worth $100.00 in the cart
And the coupon code "FIRST10" giving a $10.00 discount is already applied
When the shopper applies a second coupon code "SECOND15"
Then the message "Only one coupon can be applied per order" is displayed
And the order total remains $90.00
```

**História + wiki (RAG), com a fonte usada:**

```gherkin
Scenario: Apply a second coupon to replace an existing active coupon
Given the customer has applied coupon "FIRST10" to the order
When the customer applies a second valid coupon code "SECOND20"
Then the system displays the message "Coupon replaced"
And coupon "SECOND20" replaces "FIRST10" on the order
```

`Sources: coupons#applying-a-coupon`

O primeiro caso parece específico, e está errado: no ShopDemo, um segundo cupom *substitui* o primeiro. Executado como está, ele falha e abre um bug falso. A regra está na wiki, não na história, então nenhum prompt consegue adivinhá-la.

Nessa história, a execução só com a história escreveu 9 casos. A execução com a wiki escreveu 17, incluindo regras que só existem na documentação: pedido mínimo de $50,00 (testado em $49,99 e $50,00), um uso por cliente, produtos Clearance excluídos, descontos de 5% a 50%.

## A abordagem

Quatro passos:

1. **Ancorar cada critério na documentação.** Cada critério de aceitação dispara a própria busca na wiki do produto. O modelo recebe a história e os trechos encontrados, e cada caso cita as seções da wiki em que se baseia (`coupons#applying-a-coupon`).
2. **Validar o que volta.** A resposta precisa seguir um formato definido, usar só critérios que existem na história e ter `Given`, `When` e `Then`. Se não tiver, o modelo ganha uma nova tentativa com o erro exato.
3. **Medir em vez de achar.** Cinco histórias com gabarito (as seções da wiki e os fatos que uma boa suíte deve conter) dão nota a cada prompt e modelo com métricas determinísticas, incluindo a linha de base só com a história.
4. **Um humano revisa.** Os casos são rascunhos. As fontes citadas aceleram a revisão: quem revisa confere cada resultado esperado na seção indicada, não na documentação inteira.

```mermaid
flowchart LR
    S["História de usuário<br/>(Markdown)"] --> R[Busca na wiki<br/>uma por critério]
    W[("Wiki do produto")] -->|"ingest: um trecho por seção,<br/>embeddings locais + Qdrant"| R
    R --> P["Prompt<br/>história + critérios + trechos"]
    P --> L{{"IA<br/>mock / Claude / GPT / Gemini / Groq"}}
    L --> V{"Casos válidos?<br/>formato + critérios conhecidos<br/>+ Given/When/Then"}
    V -->|"não: nova tentativa com o erro"| L
    V -->|sim| O["Rascunho dos casos com fontes<br/>JSON / Markdown / CSV"]
    O --> H["Revisão da QA"]
    V -->|sim| M["Métricas vs. gabarito"]
    G[("5 histórias + gabarito")] --> M
    M --> RP[Relatório em Markdown]
```

## Resultados

Dois modelos de empresas diferentes, ambos em cota gratuita: Gemini 3.5 Flash e gpt-oss-120b (modelo aberto, no Groq, com raciocínio em nível baixo para caber na cota gratuita), nas cinco histórias da avaliação, 28/11/2026. `no-wiki` é a linha de base só com a história: um prompt cuidadoso de QA que pede mensagens e valores exatos, sem a wiki. `v1` e `v2` são duas versões do prompt com os trechos da wiki. Um modelo simulado que só repete os critérios é o piso. Relatórios completos: [`evals/report.md`](evals/report.md) (Gemini e mock) e [`evals/report-groq.md`](evals/report-groq.md).

| Prompt | Modelo | Histórias avaliadas | Critérios cobertos | Fontes esperadas | Fatos esperados | Duplicados | Casos |
|---|---|---|---|---|---|---|---|
| no-wiki | gemini-3.5-flash | 5 / 5 | 100% | 0% | 37% | 0% | 47 |
| no-wiki | gpt-oss-120b (Groq) | 5 / 5 | 100% | 0% | 37% | 0% | 42 |
| v1 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 96% | 0% | 37 |
| v1 | gpt-oss-120b (Groq) | 5 / 5 | 100% | 100% | 88% | 0% | 35 |
| v2 | gemini-3.5-flash | 5 / 5 | 100% | 95% | 96% | 2% | 52 |
| v2 | gpt-oss-120b (Groq) | 5 / 5 | 100% | 100% | 96% | 0% | 55 |
| v1 | mock (piso) | 5 / 5 | 100% | 63% | 4% | 0% | 30 |

- Os dois cobriram todos os critérios. A diferença não está na cobertura da história, e sim na cobertura das **regras**.
- Sem a wiki, os dois modelos encontraram cerca de um terço dos fatos esperados (37% cada): os que já estão na história e os fáceis de adivinhar. Com a wiki, de 88% a 96%. O mesmo resultado em dois modelos diferentes: o ganho vem do contexto, não do modelo.
- Sem a wiki, nenhum caso diz de onde vem o resultado esperado, então quem revisa precisa conferir cada um contra a documentação inteira.

## Lições para times de QA

O que este estudo ensinou, de um jeito que dá para aplicar com qualquer ferramenta:

- **A vantagem está no contexto, não no prompt.** Um prompt melhor pode pedir "mensagens e valores exatos", mas não entrega regras que o modelo nunca viu. O modelo chuta, e um chute confiante parece igual a uma regra de verdade.
- **Busque por critério, com o título da história.** Cada critério depende de uma regra própria, então cada um tem a sua busca. O critério sozinho é vago demais ("mostra uma mensagem de erro" combina com quase qualquer página), por isso o título da história vai junto.
- **Faça a IA citar as fontes.** Um caso que diz de onde vem o resultado esperado se revisa em segundos. Um caso sem fonte precisa ser conferido contra a documentação inteira.
- **Tire os números das histórias de teste.** As histórias da avaliação dizem "dentro do prazo permitido", não "em até 30 dias". Isso obriga o modelo a encontrar a regra e mostra se a busca funciona.
- **Comece com um gabarito pequeno e meça a linha de base.** Cinco histórias, cada uma com as seções e os fatos que uma boa suíte deve conter, bastaram para comparar "só a história" com "história + wiki". Métricas determinísticas são baratas, repetíveis e rodam no CI sem chave de API.
- **Métrica não substitui quem revisa.** Em uma execução, o modelo esperou que o imposto continuasse igual depois de um desconto. A regra do imposto fica em outra página da wiki, a busca não a trouxe e nenhuma métrica apontou o erro. A IA rascunha; a QA decide.

## Parte 2: do relato da QA ao bug estruturado

Casos de teste falham, e aí a QA escreve o bug. Na prática, ela digita o que aconteceu com as próprias palavras: passos fora de ordem, um log colado no meio, às vezes em outra língua. A parte 2 transforma esse relato nos campos que um bug do Jira pede (título, descrição, ambiente, passos, resultado esperado, resultado obtido) e liga o bug ao critério de aceite que ele quebra. A QA revisa e edita o rascunho antes de abrir o bug.

O relato é cruzado com a **história** e com o **caso de teste que falhou**. A comparação é a mesma da parte 1: só o relato (como quando a QA cola num chat) contra o relato com esse contexto.

![bug demo](docs/bug-demo.gif)

**O relato da QA (em português, do jeito que foi escrito):**

```text
Story: SHOP-20

a conta nao bloqueia. usei qa.lock@shopdemo.test e errei a senha 7 vezes seguidas, na 6a e na 7a continuou
aparecendo "Invalid email or password" e na 8a tentativa com a senha certa entrou normal.
o log do backend mostra failed_attempts=7 locked=false
safari no iphone 15, ios 18
```

As duas versões mantiveram os passos, o email, a linha de log e o ambiente. A diferença está no resultado esperado:

| | Critério violado | Resultado esperado |
|---|---|---|
| Só o relato | nenhum | "After the seventh failed login attempt the account should be locked" |
| Relato + história + caso que falhou | AC2 | "Too many attempts. Try again in 15 minutes" |

O primeiro parece certo e está errado: a ShopDemo bloqueia a conta depois de **5** tentativas. Quem ler esse bug vai testar o limite errado.

### Resultados

Oito relatos bagunçados sobre as cinco histórias (um em português, um sem ambiente, um que não cai em nenhum critério), 2026-11-28. Relatórios completos: [`evals/bug-report.md`](evals/bug-report.md) (Gemini e mock) e [`evals/bug-report-groq.md`](evals/bug-report-groq.md).

| Prompt | Modelo | Relatos avaliados | Critério certo | Fatos do resultado esperado | Fatos do relato mantidos | Ambiente certo | Valores inventados |
|---|---|---|---|---|---|---|---|
| só o relato | gemini-3.5-flash | 8 / 8 | 12% | 50% | 100% | 100% | 0% |
| só o relato | gpt-oss-120b (Groq) | 8 / 8 | 12% | 62% | 100% | 100% | 0% |
| relato + história + caso | gemini-3.5-flash | 3 / 8 (acabou a cota gratuita) | 100% | 100% | 100% | 100% | 0% |
| relato + história + caso | gpt-oss-120b (Groq) | 8 / 8 | 100% | 100% | 100% | 100% | 0% |

- **Estruturar o relato é a parte fácil.** Os dois modelos, com ou sem contexto, mantiveram todo código, mensagem e linha de log, preencheram o ambiente só com o que a QA escreveu ("Not informed" quando ela não escreveu nada) e não inventaram valores. O risco em torno do qual montamos a avaliação não apareceu neste conjunto.
- **O contexto decide se o bug está certo.** Sem a história, o bug não aponta o critério quebrado (os 12% são o único relato que não cai em nenhum) e metade dos resultados esperados são chutes sobre a regra.
- Os 50-62% sem contexto são generosos: em três relatos o fato esperado já estava no próprio relato (a QA perguntou "max is 10 per product right?").

```bash
uv run ai-test-case-study bug evals/bugs/SHOP-20-B1.md --model groq/openai/gpt-oss-120b --out bug.md
uv run ai-test-case-study evaluate-bugs --models groq/openai/gpt-oss-120b --out evals/bug-report-groq.md
```

O relato começa com `Story: <KEY>` e depois vem o texto livre; `## Failed test case` e `## Attachments` são opcionais. No trabalho esse fluxo também cria o bug no Jira, liga à task e falha o caso no Zephyr; aqui ele para no arquivo que a QA revisa.

## Experimente

Precisa do [uv](https://docs.astral.sh/uv/). Sem chave de API: o modelo simulado roda o fluxo inteiro.

```bash
uv sync
uv run ai-test-case-study ingest
uv run ai-test-case-study generate tests/fixtures/story.md --format md
```

O primeiro `ingest` baixa o modelo de embeddings (cerca de 70 MB) uma única vez.

**Um modelo real:** copie `.env.example` para `.env`, preencha o provedor que você usa e passe `--model`, por exemplo `gemini/gemini-3.5-flash` ou `groq/openai/gpt-oss-120b` (os dois têm cota gratuita) ou `anthropic/claude-opus-5-5`. `--lang pt` escreve os casos em português. `--prompt no-wiki` roda a linha de base só com a história, para comparar com os próprios olhos. Limites de uso e quedas temporárias (HTTP 429/5xx) são repetidos com espera crescente.

```bash
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --format md
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --prompt no-wiki --format md
```

**Seu próprio produto:** aponte `ingest --wiki` para uma pasta de páginas em Markdown e escreva a história no mesmo formato de [`tests/fixtures/story.md`](tests/fixtures/story.md) (os itens sob "Acceptance Criteria" viram os critérios).

## Avaliação

```bash
uv run ai-test-case-study evaluate --prompt no-wiki v1 v2 --models mock gemini/gemini-3.5-flash --out evals/report.md
uv run ai-test-case-study evaluate --prompt no-wiki v1 v2 --models groq/openai/gpt-oss-120b --out evals/report-groq.md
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
- **Sem LiteLLM.** O pacote no PyPI foi comprometido duas vezes em 2026 com código que rouba credenciais. O Claude é chamado pela Messages API, e GPT, Gemini e Groq pelo formato chat completions, todos com `httpx`.
- **Tudo local, menos a IA:** embeddings com fastembed, Qdrant em modo local, sem servidor.
- **Simulado por padrão.** O fluxo e a avaliação são testados no CI sem chaves e sem rede.
- **Atalhos conhecidos estão marcados no código** com comentários `shortcut:`.

## Estrutura

```
src/ai_test_case_study/          leitura da história, índice da wiki, geração, clientes de IA, exportação, avaliação, CLI
src/ai_test_case_study/prompts/  prompts: no-wiki (linha de base só com a história), v1, v2; bug-note-only, bug-v1
wiki/                            wiki do ShopDemo (8 páginas)
evals/stories/                   histórias da avaliação + gabarito
evals/bugs/                      relatos de bug da avaliação + gabarito (parte 2)
tests/                           pytest (sem rede; embedder e APIs falsos)
```

Testes: `uv run pytest`. O CI roda a cada push.

## Licença

MIT. O ShopDemo e sua wiki são fictícios.
