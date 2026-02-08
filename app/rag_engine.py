"""
RAG Engine - Hugging Face extractive QA. No llama-cpp, no build required.
"""

import time

from app.embeddings import get_embedding, EmbeddingError
from app.config import TOP_K_CHUNKS

_qa_pipeline = None
QA_MODEL = "distilbert-base-cased-distilled-squad"
MAX_CONTEXT_CHARS = 4000


class RAGEngineError(Exception):
    pass


def _get_qa_pipeline():
    global _qa_pipeline
    if _qa_pipeline is None:
        from transformers import pipeline
        _qa_pipeline = pipeline(
            "question-answering",
            model=QA_MODEL,
            tokenizer=QA_MODEL,
        )
    return _qa_pipeline


def _build_context(chunks: list) -> str:
    parts = []
    for c in chunks:
        text = (c.get("text") or "").strip()
        if text:
            parts.append(text)
    return "\n\n".join(parts) if parts else ""


def query(
    question: str,
    vector_store,
    top_k: int = TOP_K_CHUNKS,
) -> str:
    if not question or not isinstance(question, str):
        return "Please provide a valid question."
    question = question.strip()
    if not question:
        return "Please provide a valid question."

    try:
        query_embedding = get_embedding(question)
        if not query_embedding:
            return "Unable to process the query. Please try again."
        chunks = vector_store.search(query_embedding, top_k=top_k)
        if not chunks:
            return "The document does not contain information about that."
        context = _build_context(chunks)
        if len(context) > MAX_CONTEXT_CHARS:
            context = context[:MAX_CONTEXT_CHARS] + "..."
        if not context:
            return "The document does not contain information about that."
        pipe = _get_qa_pipeline()
        result = pipe(question=question, context=context, top_k=1)
        if isinstance(result, list):
            result = result[0] if result else {}
        answer = result.get("answer", "").strip()
        score = result.get("score", 0)
        if not answer or score < 0.01:
            return "The document does not contain information about that."
        return answer
    except EmbeddingError as e:
        return f"Embedding error: {e}"
    except Exception as e:
        return f"An error occurred: {e}"
