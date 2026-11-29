from pathlib import Path

import pytest
from pydantic import ValidationError

from ai_test_case_study.bug import load_note, parse_note
from ai_test_case_study.models import BugReport

NOTE = Path(__file__).parent / "fixtures" / "bug-note.md"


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
