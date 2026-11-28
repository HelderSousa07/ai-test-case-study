"""Scores generated test cases against reviewed expectations (gold) with deterministic metrics."""

import json
import re
from collections.abc import Callable
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

from . import generate
from .models import TestCase, TestCaseList, UserStory
from .story import load_story

LLMFactory = Callable[[str, UserStory, generate.Context], generate.LLM]  # (model, story, context) -> llm
METRICS = {
    "valid": "Valid format",
    "first_try": "Valid on 1st try",
    "coverage": "Criteria covered",
    "traceable": "Traceable sources",
    "gold_sources": "Expected sources",
    "gold_facts": "Expected facts",
    "duplicates": "Duplicates",
}
DUPLICATE_RATIO = 0.9  # text similarity above which two cases count as the same case


def load_suite(stories_dir: str | Path) -> list[tuple[UserStory, dict]]:
    """Each <KEY>.md story needs a <KEY>.gold.json next to it."""
    suite = []
    for path in sorted(Path(stories_dir).glob("*.md")):
        story = load_story(path)
        gold = json.loads(path.with_suffix(".gold.json").read_text(encoding="utf-8"))
        unknown = set(gold["criteria"]) - {ac.id for ac in story.acceptance_criteria}
        if unknown:
            raise ValueError(f"{path.name}: gold has criteria not in the story: {sorted(unknown)}")
        suite.append((story, gold))
    if not suite:
        raise ValueError(f"No stories found in {stories_dir}")
    return suite


def _text(case: TestCase) -> str:
    return f"{case.title} {case.gherkin}"


def _normalized(case: TestCase) -> str:
    return re.sub(r"\W+", " ", _text(case).lower()).strip()


def _ratio(hits: int, total: int) -> float:
    return hits / total if total else 1.0  # nothing expected means nothing missed


def score(story: UserStory, gold: dict, cases: TestCaseList | None, calls: int, wiki_ids: set[str]) -> dict:
    """All metrics are 0..1, higher is better except duplicates. A failed generation scores 0 everywhere."""
    if cases is None:
        return {m: 0.0 for m in METRICS} | {"cases": 0}
    tcs = cases.test_cases
    by_criterion = {ac.id: [c for c in tcs if c.criterion_id == ac.id] for ac in story.acceptance_criteria}
    source_hits = source_total = fact_hits = fact_total = 0
    for ac_id, expected in gold["criteria"].items():
        cited = {s for c in by_criterion[ac_id] for s in c.sources}
        text = " ".join(_text(c) for c in by_criterion[ac_id]).lower()
        source_hits += len(set(expected["sources"]) & cited)
        source_total += len(expected["sources"])
        fact_hits += sum(f.lower() in text for f in expected["facts"])
        fact_total += len(expected["facts"])
    normalized = [_normalized(c) for c in tcs]
    duplicated = {
        j for i, j in combinations(range(len(tcs)), 2) if SequenceMatcher(None, normalized[i], normalized[j]).ratio() >= DUPLICATE_RATIO
    }
    return {
        "valid": 1.0,
        "first_try": 1.0 if calls == 1 else 0.0,
        "coverage": _ratio(sum(bool(v) for v in by_criterion.values()), len(by_criterion)),
        "traceable": _ratio(sum(bool(c.sources) and set(c.sources) <= wiki_ids for c in tcs), len(tcs)),
        "gold_sources": _ratio(source_hits, source_total),
        "gold_facts": _ratio(fact_hits, fact_total),
        "duplicates": len(duplicated) / len(tcs),
        "cases": len(tcs),
    }


def run(
    suite: list[tuple[UserStory, dict]],
    contexts: dict[str, generate.Context],
    prompts: list[Path],
    models: list[str],
    make_llm: LLMFactory,
    wiki_ids: set[str],
) -> list[dict]:
    """One row per prompt x model x story. A failing model is recorded, not fatal, so the report still comes out."""
    rows = []
    for prompt in prompts:
        for model in models:
            for story, gold in suite:
                context, calls = {} if prompt.stem == generate.NO_WIKI else contexts[story.key], 0
                llm = make_llm(model, story, context)

                def counted(text: str, llm=llm) -> str:
                    nonlocal calls
                    calls += 1
                    return llm(text)

                row = {"prompt": prompt.stem, "model": model, "story": story.key, "error": "", "api_error": False}
                try:
                    row |= score(story, gold, generate.generate(story, context, counted, template=prompt), calls, wiki_ids)
                except ValueError as e:  # the model answered, but not valid test cases: a quality failure
                    row |= score(story, gold, None, calls, wiki_ids) | {"error": _oneline(e)}
                except RuntimeError as e:  # outage, quota, refusal: says nothing about quality, so kept out of averages
                    row |= {m: None for m in METRICS} | {"cases": 0, "error": _oneline(e), "api_error": True}
                rows.append(row)
    return rows


def _oneline(error: Exception) -> str:
    return " ".join(str(error).split())[:300]


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.0%}"


def report(rows: list[dict], suite: list[tuple[UserStory, dict]]) -> str:
    lines = ["# Evaluation report", ""]
    unreviewed = [s.key for s, g in suite if not g.get("reviewed")]
    if unreviewed:
        lines += [f"> **Warning:** gold not reviewed yet for {', '.join(unreviewed)}; expected sources/facts are drafts.", ""]
    lines += [
        f"{len(suite)} stories. Duplicates: lower is better; everything else: higher is better. "
        "Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages.",
        "",
        "## Summary (average over stories)",
        "",
        "| Prompt | Model | " + " | ".join(METRICS.values()) + " | Cases | API errors |",
        "|---|---|" + "---|" * (len(METRICS) + 2),
    ]
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row["prompt"], row["model"]), []).append(row)
    for (prompt, model), group in groups.items():
        scored = [r for r in group if not r["api_error"]]
        avg = {m: sum(r[m] for r in scored) / len(scored) if scored else None for m in METRICS}
        total, failed = sum(r["cases"] for r in group), len(group) - len(scored)
        lines.append(f"| {prompt} | {model} | " + " | ".join(_pct(avg[m]) for m in METRICS) + f" | {total} | {failed} |")
    lines += ["", "## Per story", "", "| Prompt | Model | Story | " + " | ".join(METRICS.values()) + " | Cases |"]
    lines.append("|---|---|---|" + "---|" * (len(METRICS) + 1))
    for r in rows:
        lines.append(
            f"| {r['prompt']} | {r['model']} | {r['story']} | " + " | ".join(_pct(r[m]) for m in METRICS) + f" | {r['cases']} |"
        )
    errors = [r for r in rows if r["error"]]
    if errors:
        lines += ["", "## Errors", ""] + [f"- {r['prompt']} / {r['model']} / {r['story']}: {r['error']}" for r in errors]
    return "\n".join(lines) + "\n"
