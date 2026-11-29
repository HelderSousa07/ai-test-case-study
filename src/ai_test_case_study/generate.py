"""Builds the prompt from story + wiki excerpts, calls the LLM and validates what comes back."""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

from pydantic import ValidationError

from .models import TestCaseList, UserStory
from .wiki import Embedder, search

LLM = Callable[[str], str]  # prompt in, raw text out
T = TypeVar("T")
Context = dict[str, list[dict]]  # criterion id -> wiki chunks, best first
DEFAULT_PROMPT = Path(__file__).parent / "prompts" / "v2.md"
LANGUAGES = {"en": "English", "pt": "Brazilian Portuguese"}
NO_WIKI = "no-wiki"  # the baseline prompt: the story alone, as when a QA pastes it into a chat, no wiki excerpts


def retrieve(story: UserStory, db_path: str | Path, embed: Embedder, k: int = 3) -> Context:
    # The story title goes with each criterion: "shows an error message" alone could match any page.
    queries = [f"{story.title}. {ac.text}" for ac in story.acceptance_criteria]
    results = search(db_path, queries, embed, k)
    return {ac.id: chunks for ac, chunks in zip(story.acceptance_criteria, results, strict=True)}


def build_prompt(
    story: UserStory, context: Context, language: str = "en", template: Path = DEFAULT_PROMPT
) -> str:
    criteria = "\n\n".join(
        f"{ac.id}: {ac.text}\n" + "\n".join(f"  [{c['id']}] {c['text']}" for c in context.get(ac.id, []))
        for ac in story.acceptance_criteria
    )
    return template.read_text(encoding="utf-8").format(
        language=LANGUAGES[language],
        schema=json.dumps(TestCaseList.model_json_schema()),
        key=story.key,
        title=story.title,
        description=story.description,
        criteria=criteria,
    )


def unfence(raw: str) -> str:
    """Models often wrap JSON in ```json fences even when told not to."""
    return re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", raw)


def parse_output(raw: str, story: UserStory) -> TestCaseList:
    cases = TestCaseList.model_validate_json(unfence(raw))
    known = {ac.id for ac in story.acceptance_criteria}
    unknown = sorted({c.criterion_id for c in cases.test_cases} - known)
    if unknown:
        raise ValueError(f"criterion_id not in the story: {unknown}. Valid ids: {sorted(known)}")
    return cases


def resolve_prompt(name: str | Path) -> Path:
    """Accepts a file path or the name of a bundled prompt ('v1', 'v2.md')."""
    path = Path(name)
    if path.is_file():
        return path
    bundled = DEFAULT_PROMPT.parent / (path.name if path.suffix else f"{path.name}.md")
    if not bundled.is_file():
        raise ValueError(f"Prompt not found: {name}")
    return bundled


def ask(prompt: str, parse: Callable[[str], T], llm: LLM) -> T:
    """Calls the LLM; if parse rejects the answer, retries once telling it what was wrong."""
    try:
        return parse(llm(prompt))
    except (ValidationError, ValueError) as error:
        retry = f"{prompt}\n\nYour previous answer was invalid:\n{error}\nAnswer again with valid JSON only."
    try:
        return parse(llm(retry))
    except (ValidationError, ValueError) as error:
        raise ValueError(f"LLM output still invalid after one retry: {error}") from error


def generate(
    story: UserStory, context: Context, llm: LLM, language: str = "en", template: Path = DEFAULT_PROMPT
) -> TestCaseList:
    return ask(build_prompt(story, context, language, template), lambda raw: parse_output(raw, story), llm)


def _gherkin(title: str, when: str, then: str) -> str:
    return f"Scenario: {title}\n  Given I am on ShopDemo\n  When {when}\n  Then {then}"


def mock_llm(story: UserStory, context: Context) -> LLM:
    """Runs without an API key: a positive and a negative case per criterion, citing the top wiki excerpt."""

    # shortcut: ignores the prompt and the language, always English; it only proves the pipeline end to end.
    def llm(prompt: str) -> str:
        cases = []
        for ac in story.acceptance_criteria:
            sources = [c["id"] for c in context.get(ac.id, [])[:1]]
            for kind, when, then in [
                ("positive", "I follow the criterion", "the system behaves as the criterion says"),
                ("negative", "I break the criterion", "the system rejects it with a clear message"),
            ]:
                cases.append({
                    "title": f"{kind.capitalize()} {ac.id}: {ac.text}",
                    "type": kind,
                    "criterion_id": ac.id,
                    "gherkin": _gherkin(ac.text, when, then),
                    "sources": sources,
                })  # fmt: skip
        return json.dumps({"test_cases": cases})

    return llm
