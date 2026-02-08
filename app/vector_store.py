"""
Vector Store - In-memory only. Cosine similarity. Top K retrieval. No disk, no FAISS.
"""

import hashlib
import sys
from pathlib import Path
from typing import List, Optional

from app.config import TOP_K_CHUNKS

sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None


def _log(msg: str) -> None:
    print(msg, flush=True)


class VectorStoreError(Exception):
    pass


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    import math
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def get_file_hash(file_path: Path) -> str:
    try:
        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception as e:
        raise VectorStoreError(f"Could not hash file: {e}") from e


def index_exists(_file_hash: str) -> bool:
    """No disk cache; always False so we always re-index (in-memory replace)."""
    return False


def safe_load_index(_file_hash: str) -> tuple[Optional["VectorStore"], str]:
    """No disk cache; always return (None, "")."""
    return (None, "")


class VectorStore:
    """In-memory store: list of chunks + list of embeddings. Cosine similarity search."""

    def __init__(self):
        self._chunks: List[dict] = []
        self._embeddings: List[List[float]] = []
        self._file_hash: Optional[str] = None

    def build(
        self,
        chunks: List[dict],
        embeddings: List[List[float]],
        file_hash: str,
        filename: str = "",
        summary: str = "",
    ) -> None:
        if not chunks or not embeddings or len(chunks) != len(embeddings):
            raise VectorStoreError("Cannot build: chunks and embeddings length mismatch")
        dim = len(embeddings[0])
        for i, e in enumerate(embeddings):
            if len(e) != dim:
                raise VectorStoreError(f"Inconsistent embedding dimension at chunk {i}")
        self._chunks = list(chunks)
        self._embeddings = [list(e) for e in embeddings]
        self._file_hash = file_hash
        _log(f"Vector store built: {len(self._chunks)} chunks in memory.")

    def search(self, query_embedding: List[float], top_k: int = TOP_K_CHUNKS) -> List[dict]:
        if not self._chunks or not self._embeddings:
            return []
        if len(query_embedding) != len(self._embeddings[0]):
            return []
        k = min(top_k, len(self._chunks))
        scores = [_cosine_similarity(query_embedding, e) for e in self._embeddings]
        indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [
            {**dict(self._chunks[i]), "score": scores[i]}
            for i in indices
        ]

    @property
    def chunk_count(self) -> int:
        return len(self._chunks)
