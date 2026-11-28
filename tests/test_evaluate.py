import json
from pathlib import Path

import pytest

from ai_test_case_study import cli, evaluate, generate, wiki
from ai_test_case_study.models import TestCaseList, UserStory

ROOT = Path(__file__).parents[1]
STORY = UserStory(title="Coupons", key="S-1", acceptance_criteria=[{"id": "AC1", "text": "a"}, {"id": "AC2", "text": "b"}])
GOLD = {
    "criteria": {
        "AC1": {"sources": ["coupons#coupon-types", "coupons#restrictions"], "facts": ["50%", "$0.00"]},
        "AC2": {"sources": ["coupons#applying-a-coupon"], "facts": []},
    }
}
WIKI_IDS = {"coupons#coupon-types", "coupons#restrictions", "coupons#applying-a-coupon"}


def case(title, criterion="AC1", sources=("coupons#coupon-types",), expected="Discount is 50%"):
    return {
        "title": title,
        "criterion_id": criterion,
        "type": "positive",
        "gherkin": f"Scenario: s\n  Given a cart\n  When I apply a coupon\n  Then {expected}",
        "sources": list(sources),
    }


def cases(*items):
    return TestCaseList.model_validate({"test_cases": list(items)})


def test_score_counts_each_metric():
    result = evaluate.score(
        STORY,
        GOLD,
        cases(
            case("Max percentage coupon"),
            case("Max percentage coupon!"),  # same text, different punctuation: duplicate
            case("Invented page", sources=["coupons#nope"]),  # not traceable
            case("No sources", sources=[]),  # not traceable
        ),
        calls=2,
        wiki_ids=WIKI_IDS,
    )
    assert result["valid"] == 1 and result["first_try"] == 0  # needed the retry
    assert result["coverage"] == 0.5  # AC2 has no case
    assert result["traceable"] == 0.5
    assert result["gold_sources"] == pytest.approx(1 / 3)  # coupon-types cited; restrictions and AC2's source missing
    assert result["gold_facts"] == 0.5  # "50%" found, "$0.00" not; AC2 expects none
    assert result["duplicates"] == 0.25 and result["cases"] == 4


def test_facts_found_in_gherkin():
    only_in_gherkin = case("Plain title", expected="a 50% discount")
    result = evaluate.score(STORY, GOLD, cases(only_in_gherkin), calls=1, wiki_ids=WIKI_IDS)
    assert result["gold_facts"] == 0.5  # "50%" hit in the Gherkin only (title has none); "$0.00" missing


def test_score_perfect_and_failed_runs():
    perfect = evaluate.score(
        STORY,
        GOLD,
        cases(
            case("Max", sources=["coupons#coupon-types", "coupons#restrictions"], expected="50%, then $0.00"),
            case("Expired coupon shows an error", "AC2", ["coupons#applying-a-coupon"], "Error shown"),
        ),
        calls=1,
        wiki_ids=WIKI_IDS,
    )
    assert {k: v for k, v in perfect.items() if k not in ("duplicates", "cases")} == dict.fromkeys(
        ["valid", "first_try", "coverage", "traceable", "gold_sources", "gold_facts"], 1.0
    )
    assert perfect["duplicates"] == 0
    failed = evaluate.score(STORY, GOLD, None, calls=2, wiki_ids=WIKI_IDS)
    assert failed["cases"] == 0 and all(failed[m] == 0 for m in evaluate.METRICS)


def test_real_suite_is_consistent():
    suite = evaluate.load_suite(ROOT / "evals" / "stories")
    assert len(suite) == 5
    ids = {c["id"] for c in wiki.load_chunks(ROOT / "wiki")}
    for _, gold in suite:
        for expected in gold["criteria"].values():
            assert set(expected["sources"]) <= ids  # gold never points at a wiki section that does not exist


def test_gold_with_unknown_criterion_is_rejected(tmp_path):
    (tmp_path / "X-1.md").write_text("# X-1: T\n\nAcceptance criteria:\n- a", encoding="utf-8")
    (tmp_path / "X-1.gold.json").write_text(json.dumps({"criteria": {"AC7": {"sources": [], "facts": []}}}), "utf-8")
    with pytest.raises(ValueError, match="AC7"):
        evaluate.load_suite(tmp_path)


def test_run_records_a_failing_model_and_keeps_going():
    suite = [(STORY, GOLD | {"reviewed": True})]
    context = {"AC1": [{"id": "coupons#coupon-types", "text": "x"}], "AC2": []}

    def down(prompt):
        raise RuntimeError('gemini/x returned HTTP 503: [{\n  "error": "busy"\n}]')

    def make(model, story, ctx):
        return {"broken": lambda prompt: "not json", "down": down}.get(model) or generate.mock_llm(story, ctx)

    models = ["mock", "broken", "down"]
    rows = evaluate.run(suite, {"S-1": context}, [generate.DEFAULT_PROMPT], models, make, WIKI_IDS)
    assert [(r["model"], r["valid"]) for r in rows] == [("mock", 1.0), ("broken", 0.0), ("down", None)]
    assert "after one retry" in rows[1]["error"]
    assert rows[2]["api_error"] and rows[2]["error"] == 'gemini/x returned HTTP 503: [{ "error": "busy" }]'
    text = evaluate.report(rows, suite)
    assert "| v2 | mock | 100% |" in text and "## Errors" in text and "Warning" not in text
    assert "gold not reviewed yet for S-1" in evaluate.report(rows, [(STORY, GOLD)])  # draft gold is flagged
    assert "| v2 | broken | 0% |" in text  # invalid output counts as a failure
    assert "| v2 | down | n/a |" in text and text.rstrip().endswith('[{ "error": "busy" }]')  # outage does not


def test_cli_evaluate_end_to_end(tmp_path, monkeypatch, embed):
    monkeypatch.setattr(wiki, "fastembed_embedder", lambda: embed)
    db, out = str(tmp_path / "db"), tmp_path / "report.md"
    cli.main(["ingest", "--wiki", str(ROOT / "wiki"), "--db", db])
    cli.main(["evaluate", "--stories", str(ROOT / "evals" / "stories"), "--wiki", str(ROOT / "wiki"),
              "--db", db, "--prompt", "v1", "v2", "--out", str(out)])  # fmt: skip
    text = out.read_text(encoding="utf-8")
    assert "| v1 | mock |" in text and "| v2 | mock |" in text
    assert "gold not reviewed" not in text  # the shipped gold is reviewed
    assert text.count("| mock | SHOP-") == 10  # 2 prompts x 5 stories


def test_no_wiki_prompt_gets_no_excerpts():
    seen, prompts = [], []

    def make(model, story, ctx):
        seen.append(ctx)
        llm = generate.mock_llm(story, ctx)
        return lambda prompt: prompts.append(prompt) or llm(prompt)

    context = {"AC1": [{"id": "coupons#coupon-types", "text": "SAVE10 gives 10% off"}], "AC2": []}
    rows = evaluate.run([(STORY, GOLD)], {"S-1": context}, [generate.resolve_prompt("no-wiki")], ["mock"], make, WIKI_IDS)
    assert seen == [{}] and "SAVE10" not in prompts[0] and "{" + "criteria}" not in prompts[0]
    assert rows[0]["prompt"] == "no-wiki" and rows[0]["traceable"] == 0.0  # no sources to cite


def test_prompt_names_resolve_to_bundled_files():
    assert generate.resolve_prompt("v2").name == "v2.md"
    with pytest.raises(ValueError, match="not found"):
        generate.resolve_prompt("v99")
