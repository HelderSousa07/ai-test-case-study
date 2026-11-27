"""Reads a user story from Markdown."""

import re
from pathlib import Path

from .models import AcceptanceCriterion, UserStory

_TITLE = re.compile(r"^#\s+(?:([A-Z][A-Z0-9]+-\d+)\s*[:\-]\s*)?(.+)$")
_HEADING = re.compile(r"^#{1,6}\s")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$")


def _split_criteria(text: str) -> tuple[str, list[AcceptanceCriterion]]:
    """Returns (description, criteria). Criteria are the bullets under an 'Acceptance Criteria' line."""
    description, criteria, in_section = [], [], False
    for line in text.splitlines():
        if "acceptance criteria" in line.lower():
            in_section = True
        elif in_section and _HEADING.match(line):
            in_section = False
        elif in_section and (m := _BULLET.match(line)):
            criteria.append(AcceptanceCriterion(id=f"AC{len(criteria) + 1}", text=m.group(1).strip()))
        elif not in_section:
            description.append(line)
    return "\n".join(description).strip(), criteria


def parse_markdown(text: str) -> UserStory:
    lines = text.strip().splitlines()
    m = _TITLE.match(lines[0]) if lines else None
    if not m:
        raise ValueError("Markdown story must start with '# KEY-1: Title' or '# Title'")
    description, criteria = _split_criteria("\n".join(lines[1:]))
    return _story(m.group(1) or "", m.group(2).strip(), description, criteria)


def _story(key: str, title: str, description: str, criteria: list[AcceptanceCriterion]) -> UserStory:
    if not criteria:
        raise ValueError("Story has no acceptance criteria (expected bullets under an 'Acceptance Criteria' heading)")
    return UserStory(key=key, title=title, description=description, acceptance_criteria=criteria)


def load_story(path: str | Path) -> UserStory:
    path = Path(path)
    return parse_markdown(path.read_text(encoding="utf-8"))
