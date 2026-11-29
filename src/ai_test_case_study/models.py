from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator


class AcceptanceCriterion(BaseModel):
    id: str  # AC1, AC2... in the order they appear in the story
    text: str


class UserStory(BaseModel):
    key: str = ""
    title: str
    description: str = ""
    acceptance_criteria: list[AcceptanceCriterion] = Field(min_length=1)


class TestCase(BaseModel):
    title: str = Field(min_length=1)
    type: Literal["positive", "negative", "edge"]
    criterion_id: str  # the acceptance criterion this case covers; drives deterministic coverage
    gherkin: str  # one "Scenario:" with Given/When/Then steps
    priority: Literal["High", "Normal", "Low"] = "Normal"  # the usual values in test management tools
    sources: list[str] = []  # wiki chunk ids the case relies on

    @field_validator("gherkin")
    @classmethod
    def _needs_given_when_then(cls, text: str) -> str:
        first_words = {line.split()[0] for line in text.splitlines() if line.strip()}
        if not {"Given", "When", "Then"} <= first_words:
            raise ValueError("gherkin must have Given, When and Then steps")
        return text


class TestCaseList(BaseModel):
    """Shape the LLM must return."""

    test_cases: list[TestCase] = Field(min_length=1)


class BugNote(BaseModel):
    """What the QA writes: free text tied to a story, optionally the failed test case and attachment names."""

    story_key: str
    text: str = Field(min_length=1)
    failed_test_case: str = ""
    attachments: list[str] = []


NonEmpty = Annotated[str, Field(min_length=1)]


class BugReport(BaseModel):
    """Shape the LLM must return: the fields a Jira bug asks for, plus the violated criterion."""

    title: NonEmpty
    description: NonEmpty
    environment: NonEmpty  # only what the QA wrote; "Not informed" otherwise
    steps: list[NonEmpty] = Field(min_length=1)
    expected_result: NonEmpty
    actual_result: NonEmpty
    criterion_id: str | None  # acceptance criterion the bug violates; None when no criterion covers it
    attachments: list[str] = []
