import json
from pathlib import Path

import pytest

from ai_test_case_study import cli, generate, wiki
from ai_test_case_study.models import TestCaseList
from ai_test_case_study.story import load_story

ROOT = Path(__file__).parents[1]
STORY = load_story(ROOT / "tests" / "fixtures" / "story.md")
CONTEXT = {"AC1": [{"id": "coupons#coupon-types", "text": "Coupons > Coupon types\n- 5% to 50%"}], "AC2": [], "AC3": []}


GHERKIN = "Scenario: s\n  Given a\n  When b\n  Then c"


def case(criterion_id="AC1"):
    return {"title": "t", "type": "positive", "criterion_id": criterion_id, "gherkin": GHERKIN}


@pytest.fixture
def story():
    return STORY


@pytest.fixture
def context():
    return CONTEXT


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    from conftest import fake_embed

    path = tmp_path_factory.mktemp("db")
    wiki.ingest(ROOT / "wiki", path, fake_embed)
    return path


def test_retrieve_finds_the_coupon_page_for_each_criterion(db, embed):
    context = generate.retrieve(STORY, db, embed)
    assert list(context) == ["AC1", "AC2", "AC3"]
    assert all(len(chunks) == 3 for chunks in context.values())
    assert context["AC2"][0]["page"] == "coupons"


def test_retrieve_without_ingest_says_what_to_do(tmp_path, embed):
    with pytest.raises(ValueError, match="ingest"):
        generate.retrieve(STORY, tmp_path / "empty", embed)


def test_prompt_has_criteria_excerpts_and_language():
    prompt = generate.build_prompt(STORY, CONTEXT, "pt")
    assert "AC2: An expired coupon" in prompt
    assert "[coupons#coupon-types] Coupons > Coupon types" in prompt
    assert "Brazilian Portuguese" in prompt and '"test_cases"' in prompt


def test_mock_llm_returns_valid_gherkin_positive_and_negative(story, context):
    cases = generate.generate(story, context, generate.mock_llm(story, context)).test_cases
    assert {c.type for c in cases} == {"positive", "negative"}
    assert len(cases) == 2 * len(story.acceptance_criteria)
    assert cases[0].sources == ["coupons#coupon-types"] and cases[2].sources == []


def test_invalid_gherkin_gets_one_retry_with_the_error(story, context):
    bad = {**case(), "gherkin": "Scenario: x\n  Given a\n  Then b"}  # no When
    prompts, answers = [], iter([json.dumps({"test_cases": [bad]}), json.dumps({"test_cases": [case()]})])

    def llm(prompt):
        prompts.append(prompt)
        return next(answers)

    assert generate.generate(story, context, llm).test_cases[0].gherkin == GHERKIN
    assert len(prompts) == 2 and "Given, When and Then" in prompts[1]


def test_accepts_json_inside_code_fences():
    fenced = "```json\n" + json.dumps({"test_cases": [case()]}) + "\n```"
    assert generate.parse_output(fenced, STORY).test_cases[0].criterion_id == "AC1"


def test_retries_once_with_the_error():
    prompts, answers = [], iter(["not json", json.dumps({"test_cases": [case()]})])

    def llm(prompt):
        prompts.append(prompt)
        return next(answers)

    assert generate.generate(STORY, CONTEXT, llm).test_cases[0].title == "t"
    assert len(prompts) == 2 and "previous answer was invalid" in prompts[1]


def test_gives_up_after_one_retry_on_unknown_criterion():
    calls = []

    def llm(prompt):
        calls.append(prompt)
        return json.dumps({"test_cases": [case("AC9")]})

    with pytest.raises(ValueError, match="AC9"):
        generate.generate(STORY, CONTEXT, llm)
    assert len(calls) == 2


def test_cli_end_to_end(tmp_path, monkeypatch, capsys, embed):
    monkeypatch.setattr(wiki, "fastembed_embedder", lambda: embed)
    db = str(tmp_path / "db")
    cli.main(["ingest", "--wiki", str(ROOT / "wiki"), "--db", db])
    cli.main(["generate", str(ROOT / "tests" / "fixtures" / "story.md"), "--db", db])
    out = capsys.readouterr().out
    cases = TestCaseList.model_validate_json(out[out.index("{"):]).test_cases
    assert len(cases) == 6 and any(c.sources for c in cases)
