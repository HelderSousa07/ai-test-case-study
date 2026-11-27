import csv
import io
from pathlib import Path

from ai_test_case_study import cli, export, wiki
from ai_test_case_study.models import TestCaseList, UserStory

ROOT = Path(__file__).parents[1]
STORY = UserStory(key="SHOP-12", title="Coupons", acceptance_criteria=[{"id": "AC1", "text": "x"}])
GHERKIN = 'Scenario: Expired\n  Given a cart\n  When I apply OLD10\n  Then I see "This coupon has expired"'
CASES = TestCaseList.model_validate({
    "test_cases": [
        {
            "title": "Expired coupon",
            "type": "negative",
            "criterion_id": "AC1",
            "priority": "High",
            "gherkin": GHERKIN,
            "sources": ["coupons#applying-a-coupon"],
        },
        {"title": "Second", "type": "positive", "criterion_id": "AC1", "gherkin": "Scenario: s\n  Given a\n  When b\n  Then c"},
    ]
})  # fmt: skip


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def test_markdown_shows_gherkin_block():
    md = export.to_markdown(STORY, CASES)
    assert md.startswith("# Test cases: SHOP-12 Coupons")
    assert "## TC-001 Expired coupon" in md and "## TC-002 Second" in md
    assert "- **Sources:** coupons#applying-a-coupon" in md and "- **Sources:** none" in md
    assert f"```gherkin\n{GHERKIN}\n```" in md and "**Type:** negative" in md


def test_csv_one_row_per_case():
    text = export.to_csv(STORY, CASES)
    assert next(csv.reader(io.StringIO(text))) == ["ID", "Title", "Type", "Criterion", "Priority", "Gherkin", "Sources"]
    assert len(list(csv.reader(io.StringIO(text)))) == 3  # header + one row per case
    data = rows(text)
    assert [(r["ID"], r["Type"]) for r in data] == [("TC-001", "negative"), ("TC-002", "positive")]
    assert data[0]["Gherkin"] == GHERKIN


def test_cli_writes_each_format(tmp_path, monkeypatch, embed):
    monkeypatch.setattr(wiki, "fastembed_embedder", lambda: embed)
    db = str(tmp_path / "db")
    cli.main(["ingest", "--wiki", str(ROOT / "wiki"), "--db", db])
    story = str(ROOT / "tests" / "fixtures" / "story.md")
    for fmt in export.FORMATS:
        out = tmp_path / f"cases.{fmt}"
        cli.main(["generate", story, "--db", db, "--format", fmt, "--out", str(out)])
        assert out.stat().st_size > 0
    assert (tmp_path / "cases.csv").read_bytes().startswith(b"\xef\xbb\xbf")  # BOM for Excel
