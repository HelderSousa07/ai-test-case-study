"""Turns generated test cases into JSON, Markdown or CSV."""

import csv
import io

from .models import TestCaseList, UserStory

def _case_id(n: int) -> str:
    return f"TC-{n:03d}"


def _csv(rows: list[list[str]]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)  # \r\n would double up when printed on Windows
    return out.getvalue()


def to_json(story: UserStory, cases: TestCaseList) -> str:
    return cases.model_dump_json(indent=2) + "\n"


# shortcut: the labels (Covers, Type, Priority, Sources) stay English even for Portuguese cases, only the Gherkin text is translated; localize them if a team needs it.
def to_markdown(story: UserStory, cases: TestCaseList) -> str:
    lines = [f"# Test cases: {' '.join(filter(None, [story.key, story.title]))}", ""]
    for n, case in enumerate(cases.test_cases, 1):
        lines += [
            f"## {_case_id(n)} {case.title}",
            "",
            f"- **Covers:** {case.criterion_id}",
            f"- **Type:** {case.type}",
            f"- **Priority:** {case.priority}",
            f"- **Sources:** {', '.join(case.sources) or 'none'}",
            "",
            "```gherkin",
            case.gherkin,
            "```",
            "",
        ]
    return "\n".join(lines)


def to_csv(story: UserStory, cases: TestCaseList) -> str:
    rows = [["ID", "Title", "Type", "Criterion", "Priority", "Gherkin", "Sources"]]
    for n, case in enumerate(cases.test_cases, 1):
        rows.append([_case_id(n), case.title, case.type, case.criterion_id, case.priority, case.gherkin, " ".join(case.sources)])
    return _csv(rows)


FORMATS = {"json": to_json, "md": to_markdown, "csv": to_csv}
