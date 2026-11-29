"""Turns a QA's free-text bug note into a structured bug report."""

import json
import re
from pathlib import Path

from .generate import LANGUAGES, LLM, ask, unfence
from .models import BugNote, BugReport, UserStory

DEFAULT_PROMPT = Path(__file__).parent / "prompts" / "bug-v1.md"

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


def build_prompt(note: BugNote, story: UserStory, language: str = "en", template: Path = DEFAULT_PROMPT) -> str:
    schema = BugReport.model_json_schema()
    del schema["properties"]["attachments"]  # copied from the note by code, not left to the model
    return template.read_text(encoding="utf-8").format(  # the note-only prompt simply ignores the story fields
        language=LANGUAGES[language],
        schema=json.dumps(schema),
        key=story.key,
        title=story.title,
        description=story.description,
        criteria="\n".join(f"{ac.id}: {ac.text}" for ac in story.acceptance_criteria),
        failed_test_case=note.failed_test_case or "None",
        note=note.text,
    )


def parse_output(raw: str, story: UserStory, note: BugNote) -> BugReport:
    report = BugReport.model_validate_json(unfence(raw))
    known = sorted(ac.id for ac in story.acceptance_criteria)
    if report.criterion_id is not None and report.criterion_id not in known:
        raise ValueError(f"criterion_id not in the story: {report.criterion_id}. Valid ids: {known} or null")
    return report.model_copy(update={"attachments": note.attachments})


def generate(
    note: BugNote, story: UserStory, llm: LLM, language: str = "en", template: Path = DEFAULT_PROMPT
) -> BugReport:
    if note.story_key != story.key:
        raise ValueError(f"Bug note is for {note.story_key} but the story is {story.key}")
    return ask(build_prompt(note, story, language, template), lambda raw: parse_output(raw, story, note), llm)


def mock_llm(note: BugNote, story: UserStory) -> LLM:
    """Runs without an API key: copies the note into the fields, never picks a criterion."""

    # shortcut: no reasoning at all, it only proves the pipeline end to end; real models do the structuring.
    def llm(prompt: str) -> str:
        lines = [line.strip() for line in note.text.splitlines() if line.strip()]
        thens = [line.strip() for line in note.failed_test_case.splitlines() if line.strip().startswith("Then")]
        return json.dumps({
            "title": lines[0][:80],
            "description": note.text,
            "environment": "Not informed",
            "steps": lines,
            "expected_result": thens[0] if thens else story.acceptance_criteria[0].text,
            "actual_result": note.text,
            "criterion_id": None,
        })  # fmt: skip

    return llm
