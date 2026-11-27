"""Splits the product wiki into chunks and stores their embeddings in a local Qdrant."""

import re
import threading
import uuid
from collections.abc import Callable
from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

COLLECTION = "wiki"
DEFAULT_DB = "qdrant_data"
Embedder = Callable[[list[str]], list[list[float]]]
# Local Qdrant locks its folder: two requests opening it at once would fail, so they take turns.
_db_lock = threading.Lock()


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def chunk_page(text: str, page: str) -> list[dict]:
    """One chunk per '## ' section. The id ('coupons#coupon-types') is what test cases cite as source."""
    title, heading, body, chunks = page, "", [], []

    def flush():
        content = "\n".join(body).strip()
        if content:
            chunk_id = f"{page}#{_slug(heading)}" if heading else page
            # Page title and heading go in the text so the embedding knows the topic of short sections.
            label = f"{title} > {heading}" if heading else title
            chunks.append({"id": chunk_id, "page": page, "heading": heading, "text": f"{label}\n{content}"})

    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            heading, body = line[3:].strip(), []
        else:
            body.append(line)
    flush()
    return chunks


def load_chunks(wiki_dir: str | Path) -> list[dict]:
    pages = sorted(Path(wiki_dir).glob("*.md"))
    if not pages:
        raise ValueError(f"No .md pages found in {wiki_dir}")
    chunks = [c for p in pages for c in chunk_page(p.read_text(encoding="utf-8"), p.stem)]
    if not chunks:
        raise ValueError(f"The .md pages in {wiki_dir} have no text")
    return chunks


def fastembed_embedder(model: str = "BAAI/bge-small-en-v1.5") -> Embedder:
    from fastembed import TextEmbedding  # imported here: loading the model is slow and tests use a fake embedder

    embedding = TextEmbedding(model)
    return lambda texts: [v.tolist() for v in embedding.embed(texts)]


def ingest(wiki_dir: str | Path, db_path: str | Path, embed: Embedder) -> int:
    """Rebuilds the collection from scratch, so running it twice never duplicates chunks."""
    chunks = load_chunks(wiki_dir)
    vectors = embed([c["text"] for c in chunks])
    with _db_lock:
        client = QdrantClient(path=str(db_path))
        try:
            if client.collection_exists(COLLECTION):
                client.delete_collection(COLLECTION)
            client.create_collection(
                COLLECTION, vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE))
            client.upsert(
                COLLECTION,
                points=[
                    PointStruct(id=str(uuid.uuid5(uuid.NAMESPACE_URL, c["id"])), vector=v, payload=c)
                    for c, v in zip(chunks, vectors, strict=True)
                ],
            )
        finally:
            client.close()
    return len(chunks)


def search(db_path: str | Path, queries: list[str], embed: Embedder, k: int = 3) -> list[list[dict]]:
    """Top-k chunks for each query, best first."""
    with _db_lock:
        client = QdrantClient(path=str(db_path))
        try:
            if not client.collection_exists(COLLECTION):
                raise ValueError(f"No wiki index in {db_path}. Run 'ai-test-case-study ingest' first.")
            return [
                [p.payload for p in client.query_points(COLLECTION, query=v, limit=k).points]
                for v in embed(queries)
            ]
        finally:
            client.close()
