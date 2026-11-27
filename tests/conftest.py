import hashlib
import re

import pytest

DIM = 64


def fake_embed(texts: list[str]) -> list[list[float]]:
    """Deterministic bag-of-words embedding: texts sharing words get similar vectors. No model download."""
    vectors = []
    for text in texts:
        v = [0.0] * DIM
        for word in re.findall(r"[a-z0-9]+", text.lower()):
            v[int(hashlib.md5(word.encode()).hexdigest(), 16) % DIM] += 1.0
        vectors.append(v)
    return vectors


@pytest.fixture
def embed():
    return fake_embed
