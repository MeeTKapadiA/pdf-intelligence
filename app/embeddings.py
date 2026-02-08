"""
Embeddings - sentence-transformers (all-MiniLM-L6-v2). Load once globally. CPU.
"""

import sys
import time
from typing import List

sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

_model = None


def _log(msg: str) -> None:
    print(msg, flush=True)


def _get_model():
    """Load SentenceTransformer once globally."""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            from app.config import EMBEDDING_MODEL_NAME
            _log(f"Loading embedding model: {EMBEDDING_MODEL_NAME}")
            _model = SentenceTransformer(EMBEDDING_MODEL_NAME)
            _log("Embedding model loaded.")
        except Exception as e:
            raise RuntimeError(f"Failed to load embedding model: {e}") from e
    return _model


class EmbeddingError(Exception):
    pass


def get_embedding(text: str) -> List[float]:
    """Single text to embedding vector."""
    if not text or not isinstance(text, str):
        raise EmbeddingError("Empty text")
    try:
        model = _get_model()
        vec = model.encode(text, convert_to_numpy=True)
        return vec.tolist()
    except Exception as e:
        raise EmbeddingError(str(e)) from e


def get_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """Batch encode. Logs time."""
    if not texts:
        return []
    try:
        model = _get_model()
        _log("Generating embeddings...")
        t0 = time.perf_counter()
        vecs = model.encode(texts, convert_to_numpy=True)
        elapsed = time.perf_counter() - t0
        _log(f"Embedding time: {elapsed:.2f}s for {len(texts)} chunks")
        return [vecs[i].tolist() for i in range(len(texts))]
    except Exception as e:
        _log(f"Embedding failed: {e}")
        raise EmbeddingError(str(e)) from e
