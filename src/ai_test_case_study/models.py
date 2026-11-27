from typing import Literal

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
