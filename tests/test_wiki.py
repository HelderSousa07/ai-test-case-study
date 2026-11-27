from pathlib import Path

import pytest
from qdrant_client import QdrantClient

from ai_test_case_study import wiki

WIKI = Path(__file__).parents[1] / "wiki"


def test_chunk_page_splits_by_section():
    text = "# Coupons\n\nIntro line.\n\n## Coupon types\n- 5% to 50%\n\n## Empty\n\n## Restrictions\n- Min order"
    chunks = wiki.chunk_page(text, "coupons")
    assert [c["id"] for c in chunks] == ["coupons", "coupons#coupon-types", "coupons#restrictions"]
    assert chunks[1]["text"] == "Coupons > Coupon types\n- 5% to 50%"
    assert chunks[1]["heading"] == "Coupon types" and chunks[1]["page"] == "coupons"


def test_real_wiki_has_unique_chunk_ids():
    chunks = wiki.load_chunks(WIKI)
    ids = [c["id"] for c in chunks]
    assert len({c["page"] for c in chunks}) == 8
    assert len(ids) == len(set(ids))


def test_ingest_stores_every_chunk_and_can_run_twice(tmp_path, embed):
    db = tmp_path / "db"
    expected = len(wiki.load_chunks(WIKI))
    assert wiki.ingest(WIKI, db, embed) == expected
    assert wiki.ingest(WIKI, db, embed) == expected  # rebuilds, no duplicates

    client = QdrantClient(path=str(db))
    try:
        assert client.count(wiki.COLLECTION).count == expected
        hit = client.query_points(wiki.COLLECTION, query=embed(["expired coupon code"])[0], limit=1).points[0]
        assert hit.payload["page"] == "coupons"
    finally:
        client.close()


def test_ingest_rejects_empty_folder(tmp_path, embed):
    with pytest.raises(ValueError, match="No .md pages"):
        wiki.ingest(tmp_path, tmp_path / "db", embed)
