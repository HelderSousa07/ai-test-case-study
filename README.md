# AI test case study

[Português](README.pt-BR.md)

Many QAs already ask an LLM for test cases: paste the user story, add a good prompt, get Gherkin back. The cases look fine, but they are **generic**. The story says *what* should happen, not the product rules that make a test case useful (exact messages, limits, prices, exceptions), so the model fills those gaps with guesses.

This case study measures what changes when the story is **crossed with the product documentation** (RAG: each acceptance criterion searches the wiki first). It runs on ShopDemo, a fictional online store, so anyone can reproduce it and adapt it to their own team. The AI drafts; a QA still reviews every case before it is used.

[Part 2](#part-2-from-a-qas-bug-note-to-a-structured-bug) takes the next step: when a case fails, it turns the QA's free-text note into a structured bug linked to the criterion it breaks.

![demo](docs/demo.gif)

## The problem: generic cases

Same story, same model (Gemini 3.5 Flash), same criterion: *"Only one coupon can be applied per order."*

**Story only (a good prompt, no documentation):**

```gherkin
Scenario: Second coupon code is rejected when one is already applied
Given the shopper has items worth $100.00 in the cart
And the coupon code "FIRST10" giving a $10.00 discount is already applied
When the shopper applies a second coupon code "SECOND15"
Then the message "Only one coupon can be applied per order" is displayed
And the order total remains $90.00
```

**Story + wiki (RAG), with the source it relied on:**

```gherkin
Scenario: Apply a second coupon to replace an existing active coupon
Given the customer has applied coupon "FIRST10" to the order
When the customer applies a second valid coupon code "SECOND20"
Then the system displays the message "Coupon replaced"
And coupon "SECOND20" replaces "FIRST10" on the order
```

`Sources: coupons#applying-a-coupon`

The first case looks specific, and it is wrong: in ShopDemo a second coupon *replaces* the first one. Run as written, it fails and opens a false bug. The rule is in the wiki, not in the story, so no prompt can guess it.

On this story, the story-only run wrote 9 cases. The run with the wiki wrote 17, including rules that exist only in the documentation: a $50.00 minimum order (tested at $49.99 and $50.00), one use per customer, Clearance products excluded, discounts from 5% to 50%.

## The approach

Four steps:

1. **Ground every criterion in the documentation.** Each acceptance criterion triggers its own search in the product wiki. The model gets the story plus the excerpts it found, and every case cites the wiki sections it relies on (`coupons#applying-a-coupon`).
2. **Validate what comes back.** The answer must match a schema, use only criteria that exist in the story, and have a `Given`, a `When` and a `Then`. If not, the model gets one retry with the exact error.
3. **Measure instead of guessing.** Five stories with a gold file (the wiki sections and facts a good suite should contain) score each prompt and model with deterministic metrics, including the story-only baseline.
4. **A human reviews.** The cases are drafts. The cited sources make the review fast: the reviewer checks each expected result against the section it points to, not against the whole documentation.

```mermaid
flowchart LR
    S["User story<br/>(Markdown)"] --> R[Search the wiki<br/>once per criterion]
    W[("Product wiki")] -->|"ingest: one chunk per section,<br/>local embeddings + Qdrant"| R
    R --> P["Prompt<br/>story + criteria + excerpts"]
    P --> L{{"LLM<br/>mock / Claude / GPT / Gemini / Groq"}}
    L --> V{"Valid cases?<br/>schema + known criteria<br/>+ Given/When/Then"}
    V -->|"no: one retry with the error"| L
    V -->|yes| O["Draft cases with sources<br/>JSON / Markdown / CSV"]
    O --> H["QA review"]
    V -->|yes| M["Eval metrics vs. gold"]
    G[("5 eval stories + gold")] --> M
    M --> RP[Markdown report]
```

## Results

Two models from different vendors, both on free tiers: Gemini 3.5 Flash and gpt-oss-120b (open weights, on Groq, low reasoning effort to fit the free tier), on the five eval stories, 2026-11-28. `no-wiki` is the story-only baseline: a careful QA prompt that asks for exact messages and values, without the wiki. `v1` and `v2` are two versions of the prompt with the wiki excerpts. A mock model that only restates the criteria is the floor. Full reports: [`evals/report.md`](evals/report.md) (Gemini and mock) and [`evals/report-groq.md`](evals/report-groq.md).

| Prompt | Model | Stories scored | Criteria covered | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|
| no-wiki | gemini-3.5-flash | 5 / 5 | 100% | 0% | 37% | 0% | 47 |
| no-wiki | gpt-oss-120b (Groq) | 5 / 5 | 100% | 0% | 37% | 0% | 42 |
| v1 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 96% | 0% | 37 |
| v1 | gpt-oss-120b (Groq) | 5 / 5 | 100% | 100% | 88% | 0% | 35 |
| v2 | gemini-3.5-flash | 5 / 5 | 100% | 95% | 96% | 2% | 52 |
| v2 | gpt-oss-120b (Groq) | 5 / 5 | 100% | 100% | 96% | 0% | 55 |
| v1 | mock (floor) | 5 / 5 | 100% | 63% | 4% | 0% | 30 |

- Both covered every criterion. The gap is not coverage of the story; it is coverage of the **rules**.
- Without the wiki, both models found about a third of the expected facts (37% each): the ones already in the story and the ones easy to guess. With the wiki, 88-96%. Same result on two different models: the gain comes from the context, not from the model.
- Without the wiki, no case can say where its expected result comes from, so the reviewer has to check every one against the whole documentation.

## Lessons for QA teams

What this study taught, in a form you can apply with any tool:

- **The edge is the context, not the prompt.** A better prompt can ask for "exact messages and values", but it cannot supply rules the model has never seen. The model guesses, and a confident guess looks just like a real rule.
- **Search per criterion, with the story title.** Each criterion depends on its own rule, so each gets its own search. The criterion alone is too vague ("shows an error message" matches almost any page), so the story title goes with it.
- **Make the AI cite its sources.** A case that says where its expected result comes from takes seconds to review. A case without sources has to be checked against the whole documentation.
- **Keep the numbers out of your test stories.** The eval stories say "within the allowed period", not "within 30 days". That forces the model to find the rule, and shows whether the search works.
- **Start with a small gold set, and measure the baseline.** Five stories, each with the sections and facts a good suite should contain, were enough to compare "story only" with "story + wiki". Deterministic metrics are cheap, repeatable, and run in CI without an API key.
- **Metrics do not replace the reviewer.** In one run the model expected the tax to stay the same after a discount. The tax rule lives on another wiki page, the search did not bring it, and no metric flagged it. The AI drafts; the QA decides.

## Part 2: from a QA's bug note to a structured bug

Test cases fail, and then a QA writes the bug. In practice the QA types what happened in their own words: the steps out of order, a log pasted in the middle, sometimes in another language. Part 2 turns that note into the fields a Jira bug asks for (title, description, environment, steps, expected result, actual result) and links it to the acceptance criterion it breaks. The QA reviews and edits the draft before opening the bug.

The note is crossed with the **user story** and the **test case that failed**. The comparison is the same as in part 1: the note alone (as when a QA pastes it into a chat) against the note with that context.

![bug demo](docs/bug-demo.gif)

**The QA's note (in Portuguese, as written):**

```text
Story: SHOP-20

a conta nao bloqueia. usei qa.lock@shopdemo.test e errei a senha 7 vezes seguidas, na 6a e na 7a continuou
aparecendo "Invalid email or password" e na 8a tentativa com a senha certa entrou normal.
o log do backend mostra failed_attempts=7 locked=false
safari no iphone 15, ios 18
```

Both versions kept the steps, the email, the log line and the environment. The difference is the expected result:

| | Violated criterion | Expected result |
|---|---|---|
| Note only | none | "After the seventh failed login attempt the account should be locked" |
| Note + story + failed test case | AC2 | "Too many attempts. Try again in 15 minutes" |

The first one sounds right and is wrong: ShopDemo locks the account after **5** attempts. A developer reading that bug would test the wrong limit.

### Results

Eight messy notes over the five stories (one in Portuguese, one without an environment, one that matches no criterion), 2026-11-28. Full reports: [`evals/bug-report.md`](evals/bug-report.md) (Gemini and mock) and [`evals/bug-report-groq.md`](evals/bug-report-groq.md).

| Prompt | Model | Notes scored | Right criterion | Expected result facts | Note facts kept | Environment right | Invented values |
|---|---|---|---|---|---|---|---|
| note only | gemini-3.5-flash | 8 / 8 | 12% | 50% | 100% | 100% | 0% |
| note only | gpt-oss-120b (Groq) | 8 / 8 | 12% | 62% | 100% | 100% | 0% |
| note + story + test case | gemini-3.5-flash | 3 / 8 (free quota ran out) | 100% | 100% | 100% | 100% | 0% |
| note + story + test case | gpt-oss-120b (Groq) | 8 / 8 | 100% | 100% | 100% | 100% | 0% |

- **Structuring a note is the easy part.** Both models, with or without context, kept every code, message and log line, filled the environment only with what the QA wrote ("Not informed" when nothing was written), and invented no values. The risk we built the eval around did not show up on this set.
- **The context decides whether the bug is right.** Without the story, the bug cannot point to the broken criterion (the 12% is the one note that matches none), and half of the expected results are guesses about the rule.
- The 50-62% without context is generous: in three notes the expected fact was already in the note (the QA asked "max is 10 per product right?").

```bash
uv run ai-test-case-study bug evals/bugs/SHOP-20-B1.md --model groq/openai/gpt-oss-120b --out bug.md
uv run ai-test-case-study evaluate-bugs --models groq/openai/gpt-oss-120b --out evals/bug-report-groq.md
```

A note starts with `Story: <KEY>`, then the free text; `## Failed test case` and `## Attachments` are optional. At work this flow also creates the bug in Jira, links it to the task and fails the test case in Zephyr; here it stops at the file the QA reviews.

## Try it

Needs [uv](https://docs.astral.sh/uv/). No API key: the mock model runs the whole pipeline.

```bash
uv sync
uv run ai-test-case-study ingest
uv run ai-test-case-study generate tests/fixtures/story.md --format md
```

The first `ingest` downloads the embedding model (about 70 MB) once.

**A real model:** copy `.env.example` to `.env`, fill in the provider you use and pass `--model`, for example `gemini/gemini-3.5-flash` or `groq/openai/gpt-oss-120b` (both have a free tier) or `anthropic/claude-opus-5-5`. `--lang pt` writes the cases in Portuguese. `--prompt no-wiki` runs the story-only baseline, to compare with your own eyes. Rate limits and temporary outages (HTTP 429/5xx) are retried with backoff.

```bash
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --format md
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --prompt no-wiki --format md
```

**Your own product:** point `ingest --wiki` to a folder of Markdown pages and write your story in the same format as [`tests/fixtures/story.md`](tests/fixtures/story.md) (the bullets under "Acceptance Criteria" become the criteria).

## Evaluation

```bash
uv run ai-test-case-study evaluate --prompt no-wiki v1 v2 --models mock gemini/gemini-3.5-flash --out evals/report.md
uv run ai-test-case-study evaluate --prompt no-wiki v1 v2 --models groq/openai/gpt-oss-120b --out evals/report-groq.md
```

The five stories in [`evals/stories/`](evals/stories/) cover coupons, login, shipping, returns and the cart.

| Metric | What it measures |
|---|---|
| Valid format | The answer parsed into valid test cases (after at most one retry) |
| Valid on 1st try | No retry was needed |
| Criteria covered | Share of acceptance criteria with at least one case |
| Traceable sources | Share of cases whose cited sources exist in the wiki |
| Expected sources | Gold wiki sections actually cited for each criterion |
| Expected facts | Gold facts (exact messages, limits, prices) found in the case titles and Gherkin |
| Duplicates | Cases that repeat an earlier case almost word for word (lower is better) |

The same output always gets the same score. API errors (outage, quota) are reported apart and kept out of the averages, so a flaky network does not look like a bad model.

## Design decisions

- **Deterministic metrics first.** An LLM judge is optional, not the base: it costs money, changes between runs and needs its own evaluation.
- **No LiteLLM.** Its PyPI package was compromised twice in 2026 with credential stealers. Claude is called through the Messages API and GPT/Gemini/Groq through the chat completions format, all with `httpx`.
- **Everything local except the LLM:** embeddings with fastembed, Qdrant in local mode, no server.
- **Mock by default.** The pipeline and the eval are tested in CI without keys or network.
- **Known shortcuts are marked in the code** with `shortcut:` comments.

## Project layout

```
src/ai_test_case_study/          story parser, wiki index, generation, LLM clients, exporters, eval, CLI
src/ai_test_case_study/prompts/  prompts: no-wiki (story-only baseline), v1, v2; bug-note-only, bug-v1
wiki/                            ShopDemo wiki (8 pages)
evals/stories/                   eval stories + gold
evals/bugs/                      eval bug notes + gold (part 2)
tests/                           pytest (no network; fake embedder and fake APIs)
```

Tests: `uv run pytest`. CI runs them on every push.

## License

MIT. ShopDemo and its wiki are fictional.
