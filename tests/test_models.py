import pytest
from pydantic import ValidationError

from ai_test_case_study.models import TestCase, TestCaseList

GOOD = 'Scenario: x\n  Given a cart\n  When I apply OLD10\n  Then I see "This coupon has expired"'
VALID = {
    "test_cases": [
        {
            "title": "Valid coupon lowers the total",
            "type": "positive",
            "criterion_id": "AC1",
            "gherkin": GOOD,
            "sources": ["coupons#rules"],
        }
    ]
}


def test_valid_llm_output_parses():
    case = TestCaseList.model_validate(VALID).test_cases[0]
    assert case.priority == "Normal" and case.type == "positive"


def test_gherkin_needs_given_when_then():
    TestCase(title="t", type="negative", criterion_id="AC1", gherkin=GOOD)
    with pytest.raises(ValidationError, match="Given, When and Then"):
        TestCase(title="t", type="negative", criterion_id="AC1", gherkin="Scenario: x\n  Given a\n  Then b")


def test_type_is_restricted():
    with pytest.raises(ValidationError):
        TestCase(title="t", type="happy", criterion_id="AC1", gherkin=GOOD)


@pytest.mark.parametrize(
    "bad",
    [
        {"test_cases": []},
        {"test_cases": [{**VALID["test_cases"][0], "gherkin": ""}]},
        {"test_cases": [{**VALID["test_cases"][0], "priority": "Urgent"}]},
        {"test_cases": [{k: v for k, v in VALID["test_cases"][0].items() if k != "criterion_id"}]},
    ],
)
def test_invalid_llm_output_is_rejected(bad):
    with pytest.raises(ValidationError):
        TestCaseList.model_validate(bad)
