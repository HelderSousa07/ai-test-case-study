# ai-test-case-study: agent instructions

Plan and decisions: `PLANO.md`.

## Commands
- `uv sync` installs; `uv run pytest` runs the tests (must pass before every commit).
- `uv run ai-test-case-study bug <note.md> --model gemini/gemini-3.5-flash` structures a QA's bug note (no ingest needed); `evaluate-bugs --models mock gemini/gemini-3.5-flash --out evals/bug-report.md` compares `bug-note-only` with `bug-v1`.
- `uv run ai-test-case-study ingest`, then `generate <story.md>` or `evaluate --prompt v1 v2 --models mock gemini/gemini-3.5-flash --out evals/report.md`.

## Layout
- `src/ai_test_case_study/models.py`: Pydantic models (user story, test case). LLM output is always validated against these.
- `src/ai_test_case_study/story.py`: parses a user story from Markdown.
- `src/ai_test_case_study/wiki.py`: wiki chunks, embeddings, local Qdrant (ingest/search).
- `src/ai_test_case_study/generate.py` + `prompts/`: retrieval per criterion, prompt, LLM output validation with one retry, mock LLM.
- `src/ai_test_case_study/bug.py`: part 2, a QA's free-text bug note (+ story + failed test case) to a structured `BugReport`.
- `src/ai_test_case_study/llm.py`: Claude/GPT/Gemini/Groq over plain HTTP (no LiteLLM: compromised on PyPI in 2026).
- `src/ai_test_case_study/export.py`: json, md, csv.
- `src/ai_test_case_study/evaluate.py`: deterministic eval metrics and Markdown report.
- `src/ai_test_case_study/cli.py`: `ingest`, `generate`, `evaluate`.
- `evals/stories/`: eval stories, each with a `<KEY>.gold.json` (expected wiki sources and facts per criterion). Gold is drafted by the agent and reviewed by Helder: set `"reviewed": true` only after that review.
- `evals/bugs/`: QA bug notes (`<KEY>-B<n>.md`), each with a `.gold.json` (violated criterion, facts expected in the expected result, note facts that must not be lost, environment facts). Same review rule as the story gold.
- `tests/`: pytest; `tests/fixtures/` holds a sample story.

## Rules
- Smallest change that solves the whole problem. No speculative options or abstractions.
- Never cut: validation of LLM output (Pydantic + one retry), security, anything requested.
- A shortcut with a known limit gets `# shortcut: <limit>, <when to upgrade>`.
- No real companies; the product is the fictional ShopDemo. No secrets in the repo (`.env` is ignored).
- This is a case study, not a product: no integrations with test management or issue tracking tools.
- Wiki and test cases in English; Portuguese output is an option.
