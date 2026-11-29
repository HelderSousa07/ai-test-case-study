"""Turns a QA's free-text bug note into a structured bug report."""

import re
from pathlib import Path

from .models import BugNote

_STORY = re.compile(r"^Story:\s*([A-Z][A-Z0-9]+-\d+)\s*$", re.IGNORECASE)
_SECTIONS = {"failed test case": "failed_test_case", "attachments": "attachments"}
_BULLET = re.compile(r"^\s*[-*+]\s+(.+)$")


def parse_note(text: str) -> BugNote:
    """First line 'Story: KEY'; then free text; optional '## Failed test case' and '## Attachments' sections."""
    lines = text.strip().splitlines()
    m = _STORY.match(lines[0].strip()) if lines else None
    if not m:
        raise ValueError("Bug note must start with 'Story: KEY-1'")
    parts: dict[str, list[str]] = {"text": [], "failed_test_case": [], "attachments": []}
    current = "text"
    for line in lines[1:]:
        heading = line.lstrip("#").strip().lower() if line.startswith("## ") else None
        if heading in _SECTIONS:
            current = _SECTIONS[heading]
        else:
            parts[current].append(line)  # any other heading is part of the QA's own text
    attachments = [b.group(1).strip() for line in parts["attachments"] if (b := _BULLET.match(line))]
    return BugNote(
        story_key=m.group(1).upper(),
        text="\n".join(parts["text"]).strip(),
        failed_test_case="\n".join(parts["failed_test_case"]).strip(),
        attachments=attachments,
    )


def load_note(path: str | Path) -> BugNote:
    return parse_note(Path(path).read_text(encoding="utf-8"))
