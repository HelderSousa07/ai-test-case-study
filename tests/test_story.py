from pathlib import Path

import pytest

from ai_test_case_study.story import load_story, parse_markdown

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTED = [
    "A valid coupon reduces the order total by its discount.",
    'An expired coupon shows the message "This coupon has expired".',
    "Only one coupon can be applied per order.",
]


def test_markdown_story():
    story = load_story(FIXTURES / "story.md")
    assert story.key == "SHOP-12"
    assert story.title == "Apply a discount coupon at checkout"
    assert story.description.startswith("As a shopper")
    assert "Acceptance" not in story.description
    assert "Out of scope: gift cards." in story.description  # later sections stay as context
    assert [c.text for c in story.acceptance_criteria] == EXPECTED
    assert [c.id for c in story.acceptance_criteria] == ["AC1", "AC2", "AC3"]


def test_markdown_without_key():
    story = parse_markdown("# Login\n\nAcceptance criteria:\n- Wrong password shows an error")
    assert story.key == "" and story.title == "Login"
    assert story.acceptance_criteria[0].text == "Wrong password shows an error"


@pytest.mark.parametrize("text", ["", "no title here", "# Title\n\nJust a description."])
def test_markdown_rejects_bad_story(text):
    with pytest.raises(ValueError):
        parse_markdown(text)
