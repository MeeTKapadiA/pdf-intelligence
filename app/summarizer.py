"""
Summarizer - Extractive summary via sumy (no LLM). Works offline, no build required.
"""

import sys
from io import StringIO

sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

TRUNCATE_CHARS = 50000
SUMMARY_SENTENCES = 10


def _log(msg: str) -> None:
    print(msg, flush=True)


def generate_summary(full_text: str) -> str:
    if not full_text or not isinstance(full_text, str):
        return "No content available to summarize."
    text = full_text.strip()
    if not text:
        return "No content available to summarize."
    try:
        if len(text) > TRUNCATE_CHARS:
            text = text[:TRUNCATE_CHARS] + "\n\n[... truncated ...]"
        _log("Generating summary (extractive)...")
        try:
            import nltk
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
        except Exception:
            pass
        from sumy.parsers.plaintext import PlaintextParser
        from sumy.nlp.tokenizers import Tokenizer
        from sumy.summarizers.lex_rank import LexRankSummarizer

        parser = PlaintextParser.from_string(text, Tokenizer("english"))
        summarizer = LexRankSummarizer()
        sentences = summarizer(parser.document, SUMMARY_SENTENCES)
        summary = " ".join(str(s) for s in sentences)
        if not summary:
            return "Unable to generate summary."
        return summary.strip()
    except Exception as e:
        _log(f"Summary failed: {e}")
        return f"Unable to generate summary: {e}"
