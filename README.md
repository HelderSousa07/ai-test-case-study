# AI test case study

[Português](README.pt-BR.md)

A case study on using an LLM to draft manual test cases from user stories: **grounded in the product documentation, validated, and measured**. It runs on ShopDemo, a fictional online store, so anyone can reproduce it and adapt it to their own team.

![demo](docs/demo.gif)

## The problem

Writing test cases from a user story is slow, and the result depends on who writes it. The business rules a good case needs (exact messages, limits, prices) are spread across the product documentation, not in the story. Asking a chatbot for test cases is fast, but it fills those gaps with plausible inventions, and nobody can tell how good the output is.

## The approach

Three ideas, each one a step in the pipeline:

1. **Ground every criterion in the documentation.** Each acceptance criterion triggers its own search in the product wiki. The model gets the story plus the excerpts it found, and every case cites the wiki sections it relies on (`coupons#applying-a-coupon`), so a reviewer can check it in seconds.
2. **Validate what comes back.** The answer must match a schema, use only criteria that exist in the story, and have a `Given`, a `When` and a `Then`. If not, the model gets one retry with the exact error.
3. **Measure instead of guessing.** Five stories with a gold file (the wiki sections and facts a good suite should contain) score each prompt and model with deterministic metrics. A prompt change is kept only if the numbers say it is better.

```mermaid
flowchart LR
    S["User story<br/>(Markdown)"] --> R[Search the wiki<br/>once per criterion]
    W[("Product wiki")] -->|"ingest: one chunk per section,<br/>local embeddings + Qdrant"| R
    R --> P["Prompt<br/>story + criteria + excerpts"]
    P --> L{{"LLM<br/>mock / Claude / GPT / Gemini"}}
    L --> V{"Valid cases?<br/>schema + known criteria<br/>+ Given/When/Then"}
    V -->|"no: one retry with the error"| L
    V -->|yes| O["Gherkin cases with sources<br/>JSON / Markdown / CSV"]
    V -->|yes| M["Eval metrics vs. gold"]
    G[("5 eval stories + gold")] --> M
    M --> RP[Markdown report]
```

## Results

Two prompt versions, a mock model as the floor and Gemini 3.5 Flash (free tier), 2026-11-27, 20 of 20 runs finished. Full report: [`evals/report.md`](evals/report.md). The gold is a draft that has not been reviewed yet.

| Prompt | Model | Stories scored | Criteria covered | Expected sources | Expected facts | Duplicates | Cases |
|---|---|---|---|---|---|---|---|
| v1 | mock | 5 / 5 | 100% | 67% | 15% | 0% | 30 |
| v1 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 95% | 0% | 35 |
| v2 | gemini-3.5-flash | 5 / 5 | 100% | 100% | 100% | 4% | 51 |

- The mock only restates the criteria, so it finds 15% of the expected facts. A real model grounded in the wiki finds 95-100% of them.
- Every run produced valid cases on the first try, and every cited source exists in the wiki.
- v2 found every expected fact and wrote more cases (51 vs 35), at the cost of a few near-duplicates (22% on one story). Without the metrics, "v2 writes more cases" would have looked like a plain win.

## Lessons for QA teams

What this study taught, in a form you can apply with any tool:

- **Search per criterion, with the story title.** Each criterion depends on its own rule, so each gets its own search. The criterion alone is too vague ("shows an error message" matches almost any page), so the story title goes with it.
- **Make the AI cite its sources.** A case that says where its expected result comes from takes seconds to review. A case without sources has to be checked against the whole documentation.
- **Keep the numbers out of your test stories.** The eval stories say "within the allowed period", not "within 30 days". That forces the model to find the rule, and shows whether the search works.
- **Start with a small gold set.** Five stories, each with the sections and facts a good suite should contain, were enough to compare two prompts. Deterministic metrics are cheap, repeatable, and run in CI without an API key.
- **Measure the floor.** A fake model that only restates the criteria shows how much of the score comes from the AI and how much comes for free.
- **Metrics do not replace the reviewer.** In one run the model expected the tax to stay the same after a discount. The tax rule lives on another wiki page, the search did not bring it, and no metric flagged it. The AI drafts; the QA decides.

## Try it

Needs [uv](https://docs.astral.sh/uv/). No API key: the mock model runs the whole pipeline.

```bash
uv sync
uv run ai-test-case-study ingest
uv run ai-test-case-study generate tests/fixtures/story.md --format md
```

The first `ingest` downloads the embedding model (about 70 MB) once.

**A real model:** copy `.env.example` to `.env`, fill in the provider you use and pass `--model`, for example `gemini/gemini-3.5-flash` (Gemini has a free tier) or `anthropic/claude-opus-5-5`. `--lang pt` writes the cases in Portuguese. Rate limits and temporary outages (HTTP 429/5xx) are retried with backoff.

```bash
uv run ai-test-case-study generate tests/fixtures/story.md --model gemini/gemini-3.5-flash --format csv --out cases.csv
```

**Your own product:** point `ingest --wiki` to a folder of Markdown pages and write your story in the same format as [`tests/fixtures/story.md`](tests/fixtures/story.md) (the bullets under "Acceptance Criteria" become the criteria).

## Evaluation

```bash
uv run ai-test-case-study evaluate --prompt v1 v2 --models mock gemini/gemini-3.5-flash --out evals/report.md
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
- **No LiteLLM.** Its PyPI package was compromised twice in 2026 with credential stealers. Claude is called through the Messages API and GPT/Gemini through the chat completions format, all with `httpx`.
- **Everything local except the LLM:** embeddings with fastembed, Qdrant in local mode, no server.
- **Mock by default.** The pipeline and the eval are tested in CI without keys or network.
- **Known shortcuts are marked in the code** with `shortcut:` comments.

## Project layout

```
src/ai_test_case_study/          story parser, wiki index, generation, LLM clients, exporters, eval, CLI
src/ai_test_case_study/prompts/  prompt versions (v1, v2)
wiki/                            ShopDemo wiki (8 pages)
evals/stories/                   eval stories + gold
tests/                           pytest (no network; fake embedder and fake APIs)
```

Tests: `uv run pytest`. CI runs them on every push.

## License

MIT. ShopDemo and its wiki are fictional.
