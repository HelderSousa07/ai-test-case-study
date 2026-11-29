import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from ai_test_case_study import bug, cli, evaluate, generate
from ai_test_case_study.bug import load_note, parse_note
from ai_test_case_study.models import BugReport
from ai_test_case_study.story import load_story

ROOT = Path(__file__).parents[1]
NOTE = ROOT / "tests" / "fixtures" / "bug-note.md"
STORY = load_story(ROOT / "evals" / "stories" / "SHOP-12.md")


def answers(*replies):
    """Fake LLM that returns the replies in order and records the prompts it got."""
    prompts, it = [], iter(replies)

    def llm(prompt):
        prompts.append(prompt)
        return next(it)

    return llm, prompts


def report(**changes):
    fields = {
        "title": "Expired coupon is accepted",
        "description": "d",
        "environment": "Not informed",
        "steps": ["Apply SUMMER10"],
        "expected_result": "This coupon has expired",
        "actual_result": "Coupon applied",
        "criterion_id": "AC2",
    }
    return fields | changes


def test_note_splits_story_text_test_case_and_attachments():
    note = load_note(NOTE)
    assert note.story_key == "SHOP-12"
    assert note.text.startswith("went to checkout") and "chrome 131" in note.text
    assert note.failed_test_case.startswith("Scenario: Expired coupon")
    assert note.attachments == ["checkout.png", "console.log"]


def test_note_without_optional_sections_keeps_other_headings_as_text():
    note = parse_note("story: shop-20\n\n## what I did\nclicked buy")
    assert note.story_key == "SHOP-20"
    assert note.text == "## what I did\nclicked buy"
    assert note.failed_test_case == "" and note.attachments == []


@pytest.mark.parametrize("text", ["", "clicked buy", "Story: SHOP-12\n\n## Attachments\n- a.png"])
def test_note_needs_story_line_and_text(text):
    with pytest.raises((ValueError, ValidationError)):
        parse_note(text)


def test_bug_report_accepts_no_criterion():
    assert BugReport.model_validate(report(criterion_id=None)).criterion_id is None


@pytest.mark.parametrize("change", [{"steps": []}, {"steps": [""]}, {"title": ""}, {"actual_result": ""}])
def test_bug_report_rejects_empty_fields(change):
    with pytest.raises(ValidationError):
        BugReport.model_validate(report(**change))


def test_prompt_has_story_test_case_and_note_but_no_attachments_field():
    prompt = bug.build_prompt(load_note(NOTE), STORY, "pt")
    assert "AC2: An expired coupon" in prompt and "Then I see" in prompt and "SUMMER10" in prompt
    assert "Brazilian Portuguese" in prompt and '"actual_result"' in prompt and '"attachments"' not in prompt


def test_note_only_prompt_leaves_the_story_out():
    prompt = bug.build_prompt(load_note(NOTE), STORY, template=generate.resolve_prompt("bug-note-only"))
    assert "SUMMER10" in prompt and "AC2" not in prompt and "Then I see" not in prompt


def test_attachments_come_from_the_note_not_the_model():
    llm, _ = answers("```json\n" + json.dumps(report(attachments=["made-up.png"])) + "\n```")
    assert bug.generate(load_note(NOTE), STORY, llm).attachments == ["checkout.png", "console.log"]


def test_unknown_criterion_gets_one_retry_with_the_error():
    llm, prompts = answers(json.dumps(report(criterion_id="AC9")), json.dumps(report()))
    assert bug.generate(load_note(NOTE), STORY, llm).criterion_id == "AC2"
    assert len(prompts) == 2 and "AC9" in prompts[1] and "or null" in prompts[1]


def test_gives_up_after_one_retry():
    llm, prompts = answers("not json", json.dumps(report(steps=[])))
    with pytest.raises(ValueError, match="after one retry"):
        bug.generate(load_note(NOTE), STORY, llm)
    assert len(prompts) == 2


def test_note_for_another_story_is_rejected():
    with pytest.raises(ValueError, match="SHOP-20"):
        bug.generate(parse_note("Story: SHOP-20\nclicked buy"), STORY, bug.mock_llm(load_note(NOTE), STORY))


def test_mock_uses_the_failed_test_case_and_picks_no_criterion():
    note = load_note(NOTE)
    result = bug.generate(note, STORY, bug.mock_llm(note, STORY))
    assert result.expected_result == 'Then I see "This coupon has expired"' and result.criterion_id is None


def test_cli_bug_writes_markdown_for_review(tmp_path, capsys):
    out = tmp_path / "bug.md"
    cli.main(["bug", str(NOTE), "--stories", str(ROOT / "evals" / "stories"), "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    assert "## Steps to reproduce" in text and "SHOP-12" in text and "- checkout.png" in text
    assert "review and edit" in capsys.readouterr().out


@pytest.mark.parametrize("path", sorted((ROOT / "evals" / "bugs").glob("*.md")), ids=lambda p: p.stem)
def test_eval_note_and_gold_agree(path):
    """Every gold fact must be findable in what the model gets, or the eval would punish the model for our mistake."""
    note = load_note(path)
    story = load_story(ROOT / "evals" / "stories" / f"{note.story_key}.md")
    gold = json.loads(path.with_suffix(".gold.json").read_text(encoding="utf-8"))
    text, story_text = note.text.lower(), (path.parents[1] / "stories" / f"{note.story_key}.md").read_text(encoding="utf-8").lower()
    assert gold["criterion_id"] in {None} | {ac.id for ac in story.acceptance_criteria}
    assert all(f.lower() in text for f in gold["note_facts"] + gold["environment_facts"])
    assert all(f.lower() in f"{story_text} {note.failed_test_case.lower()} {text}" for f in gold["expected_facts"])


def test_score_bug_rewards_facts_and_flags_invented_values():
    note, gold = load_note(NOTE), {"criterion_id": "AC2", "expected_facts": ["This coupon has expired"],
                                   "note_facts": ["SUMMER10", "Coupon applied"], "environment_facts": ["Chrome 131"]}  # fmt: skip
    good = BugReport.model_validate(report(
        environment="Chrome 131 on Windows", steps=["Apply SUMMER10 with 2 items"],
        expected_result='"This coupon has expired" is shown', actual_result='"Coupon applied" and 10% off'))  # fmt: skip
    scores = evaluate.score_bug(note, STORY, gold, good, calls=1)
    assert scores | {"cases": 1} == {"valid": 1.0, "first_try": 1.0, "criterion": 1.0, "expected": 1.0, "kept": 1.0,
                                     "environment": 1.0, "invented": 0.0, "cases": 1}  # fmt: skip
    made_up = good.model_copy(update={"environment": "Not informed", "actual_result": '"Coupon applied", total $29.99'})
    scores = evaluate.score_bug(note, STORY, gold, made_up, calls=2)
    assert scores["invented"] == pytest.approx(1 / 3) and scores["environment"] == 0.0 and scores["first_try"] == 0.0
    assert evaluate.score_bug(note, STORY, gold, None, calls=2)["invented"] == 1.0  # invalid output is the worst


def test_score_bug_wants_not_informed_when_the_note_has_no_environment():
    gold = {"criterion_id": None, "expected_facts": [], "note_facts": [], "environment_facts": []}
    note = parse_note("Story: SHOP-12\nclicked buy")
    assert evaluate.score_bug(note, STORY, gold, BugReport.model_validate(report()), 1)["environment"] == 1.0
    guessed = BugReport.model_validate(report(environment="Chrome"))
    assert evaluate.score_bug(note, STORY, gold, guessed, 1)["environment"] == 0.0


def test_cli_evaluate_bugs_end_to_end(tmp_path):
    out = tmp_path / "bugs.md"
    cli.main(["evaluate-bugs", "--bugs", str(ROOT / "evals" / "bugs"), "--stories", str(ROOT / "evals" / "stories"),
              "--out", str(out)])  # fmt: skip
    text = out.read_text(encoding="utf-8")
    assert "| bug-note-only | mock |" in text and "| bug-v1 | mock |" in text and "Invented values" in text
    assert "gold not reviewed" not in text and text.count("| mock | SHOP-") == 16  # 2 prompts x 8 notes
