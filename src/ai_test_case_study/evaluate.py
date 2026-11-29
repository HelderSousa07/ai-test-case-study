"""Scores generated test cases against reviewed expectations (gold) with deterministic metrics."""

import json
import re
from collections.abc import Callable
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

from . import bug, generate
from .bug import load_note
from .models import BugNote, BugReport, TestCase, TestCaseList, UserStory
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
    intro = (
        f"{len(suite)} stories. Duplicates: lower is better; everything else: higher is better. "
        "Invalid output scores 0 on every metric. API errors (outage, quota) are left out of the averages."
    )
    return _render(rows, [s.key for s, g in suite if not g.get("reviewed")], intro, METRICS, "Story", "Cases")


def _render(rows: list[dict], unreviewed: list[str], intro: str, metrics: dict, unit: str, count: str) -> str:
    lines = ["# Evaluation report", ""]
    if unreviewed:
        lines += [f"> **Warning:** gold not reviewed yet for {', '.join(unreviewed)}; expected sources/facts are drafts.", ""]
    lines += [
        intro,
        "",
        f"## Summary (average per {unit.lower()})",
        "",
        "| Prompt | Model | " + " | ".join(metrics.values()) + f" | {count} | API errors |",
        "|---|---|" + "---|" * (len(metrics) + 2),
    ]
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row["prompt"], row["model"]), []).append(row)
    for (prompt, model), group in groups.items():
        scored = [r for r in group if not r["api_error"]]
        avg = {m: sum(r[m] for r in scored) / len(scored) if scored else None for m in metrics}
        total, failed = sum(r["cases"] for r in group), len(group) - len(scored)
        lines.append(f"| {prompt} | {model} | " + " | ".join(_pct(avg[m]) for m in metrics) + f" | {total} | {failed} |")
    lines += ["", f"## Per {unit.lower()}", "", f"| Prompt | Model | {unit} | " + " | ".join(metrics.values()) + f" | {count} |"]
    lines.append("|---|---|---|" + "---|" * (len(metrics) + 1))
    for r in rows:
        lines.append(
            f"| {r['prompt']} | {r['model']} | {r['story']} | " + " | ".join(_pct(r[m]) for m in metrics) + f" | {r['cases']} |"
        )
    errors = [r for r in rows if r["error"]]
    if errors:
        lines += ["", "## Errors", ""] + [f"- {r['prompt']} / {r['model']} / {r['story']}: {r['error']}" for r in errors]
    return "\n".join(lines) + "\n"


# Part 2: bug reports. A row's "story" holds the bug note id, so the same report table works.
BUG_METRICS = {
    "valid": "Valid format",
    "first_try": "Valid on 1st try",
    "criterion": "Right criterion",
    "expected": "Expected result facts",
    "kept": "Note facts kept",
    "environment": "Environment right",
    "invented": "Invented values",
}
# Values a bug report could invent: money, percentages, numbers of 2+ digits not glued to letters, and quoted text.
# Codes like SUMMER10 are checked as note facts instead.
# shortcut: single digits are skipped (step numbers, "2 items" would be noise); a wrong single digit goes unseen.
_VALUES = re.compile(r'\$\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?%|(?<![A-Za-z\d.])(?:\d+\.\d+|\d{2,})(?![A-Za-z\d.])|"([^"]+)"|“([^”]+)”')
NOT_INFORMED = "not informed"


def load_bug_suite(bugs_dir: str | Path, stories_dir: str | Path) -> list[tuple[str, BugNote, UserStory, dict]]:
    """Each <ID>.md bug note needs a <ID>.gold.json next to it and its story in stories_dir."""
    suite = []
    for path in sorted(Path(bugs_dir).glob("*.md")):
        note = load_note(path)
        story = load_story(Path(stories_dir) / f"{note.story_key}.md")
        gold = json.loads(path.with_suffix(".gold.json").read_text(encoding="utf-8"))
        if gold["criterion_id"] not in {None} | {ac.id for ac in story.acceptance_criteria}:
            raise ValueError(f"{path.name}: gold criterion {gold['criterion_id']} not in {story.key}")
        suite.append((path.stem, note, story, gold))
    if not suite:
        raise ValueError(f"No bug notes found in {bugs_dir}")
    return suite


def _values(text: str) -> set[str]:
    return {next(filter(None, m.groups()), m.group(0)).strip().lower() for m in _VALUES.finditer(text)}


def _found(facts: list[str], text: str) -> float:
    return _ratio(sum(f.lower() in text.lower() for f in facts), len(facts))


def score_bug(note: BugNote, story: UserStory, gold: dict, report: BugReport | None, calls: int) -> dict:
    """All metrics are 0..1; higher is better except invented values. A failed generation scores the worst everywhere."""
    if report is None:
        return {m: 0.0 for m in BUG_METRICS} | {"invented": 1.0, "cases": 0}
    inputs = " ".join([note.text, note.failed_test_case, story.title, story.description]
                      + [ac.text for ac in story.acceptance_criteria]).lower()  # fmt: skip
    output = " ".join([report.title, report.description, report.environment, *report.steps,
                       report.expected_result, report.actual_result])  # fmt: skip
    values = _values(output)
    env = report.environment.lower()
    return {
        "valid": 1.0,
        "first_try": 1.0 if calls == 1 else 0.0,
        "criterion": 1.0 if report.criterion_id == gold["criterion_id"] else 0.0,
        "expected": _found(gold["expected_facts"], report.expected_result),
        "kept": _found(gold["note_facts"], " ".join([report.actual_result, *report.steps])),
        "environment": _found(gold["environment_facts"], env) if gold["environment_facts"] else float(NOT_INFORMED in env),
        "invented": sum(v not in inputs for v in values) / len(values) if values else 0.0,
        "cases": 1,
    }


def run_bugs(
    suite: list[tuple[str, BugNote, UserStory, dict]],
    prompts: list[Path],
    models: list[str],
    make_llm: Callable[[str, BugNote, UserStory], generate.LLM],
) -> list[dict]:
    """One row per prompt x model x bug note; same error handling as run()."""
    rows = []
    for prompt in prompts:
        for model in models:
            for key, note, story, gold in suite:
                calls, llm = 0, make_llm(model, note, story)

                def counted(text: str, llm=llm) -> str:
                    nonlocal calls
                    calls += 1
                    return llm(text)

                row = {"prompt": prompt.stem, "model": model, "story": key, "error": "", "api_error": False}
                try:
                    row |= score_bug(note, story, gold, bug.generate(note, story, counted, template=prompt), calls)
                except ValueError as e:
                    row |= score_bug(note, story, gold, None, calls) | {"error": _oneline(e)}
                except RuntimeError as e:
                    row |= {m: None for m in BUG_METRICS} | {"cases": 0, "error": _oneline(e), "api_error": True}
                rows.append(row)
    return rows


def bug_report(rows: list[dict], suite: list[tuple[str, BugNote, UserStory, dict]]) -> str:
    intro = (
        f"{len(suite)} bug notes. Invented values (money, numbers, quoted text that appear in no input): lower is better; "
        "everything else: higher is better. Invalid output scores the worst on every metric. "
        "API errors (outage, quota) are left out of the averages."
    )
    unreviewed = [key for key, *_, gold in suite if not gold.get("reviewed")]
    return _render(rows, unreviewed, intro, BUG_METRICS, "Bug note", "Bugs")
