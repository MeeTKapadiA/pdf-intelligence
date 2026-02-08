"""
PDF Parser - Full debug logging, per-page progress, ETA.
"""

import re
import sys
import time
from pathlib import Path
from typing import Optional

try:
    import fitz
except ImportError:
    fitz = None

from app.config import CHUNK_SIZE, CHUNK_OVERLAP

# Force unbuffered stdout for real-time logs
sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None


class PDFParseError(Exception):
    pass


def _log(msg: str) -> None:
    """Print immediately."""
    print(msg, flush=True)


def _normalize_whitespace(text: str) -> str:
    if not text or not isinstance(text, str):
        return ""
    try:
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
    except Exception:
        return text


def _detect_repeated_lines(page_texts: list[str], min_pages: int = 2) -> set[str]:
    if not page_texts or len(page_texts) < min_pages:
        return set()
    try:
        line_counts: dict[str, int] = {}
        for text in page_texts:
            lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
            seen: set[str] = set()
            for ln in lines:
                if len(ln) < 3:
                    continue
                key = ln[:100]
                if key not in seen:
                    seen.add(key)
                    line_counts[key] = line_counts.get(key, 0) + 1
        threshold = max(2, len(page_texts) // 2)
        return {k for k, v in line_counts.items() if v >= threshold}
    except Exception:
        return set()


def _remove_headers_footers(page_text: str, repeated: set[str]) -> str:
    if not repeated:
        return page_text
    try:
        lines = page_text.split("\n")
        kept = []
        for ln in lines:
            stripped = ln.strip()
            if not stripped:
                kept.append(ln)
                continue
            if stripped[:100] in repeated:
                continue
            if re.match(r"^\d{1,5}$", stripped):
                continue
            kept.append(ln)
        return "\n".join(kept)
    except Exception:
        return page_text


def _remove_duplicate_paragraphs(text: str) -> str:
    if not text:
        return ""
    try:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        seen: set[str] = set()
        unique = []
        for p in paragraphs:
            key = p[:200]
            if key not in seen:
                seen.add(key)
                unique.append(p)
        return "\n\n".join(unique)
    except Exception:
        return text


def _clean_text(text: str, page_texts: Optional[list[str]] = None) -> str:
    if not text or not isinstance(text, str):
        return ""
    try:
        text = _normalize_whitespace(text)
        if page_texts:
            repeated = _detect_repeated_lines(page_texts)
            text = _remove_headers_footers(text, repeated)
        text = _remove_duplicate_paragraphs(text)
        return _normalize_whitespace(text)
    except Exception:
        return text


def _chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    if not text or len(text) <= chunk_size:
        return [text.strip()] if text and text.strip() else []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if end < len(text):
            last_period = chunk.rfind(". ")
            last_newline = chunk.rfind("\n")
            bp = max(last_period + 1, last_newline + 1) if last_period >= 0 or last_newline >= 0 else len(chunk)
            if bp > chunk_size // 2:
                chunk = chunk[:bp].rstrip()
                end = start + len(chunk)
        chunk = chunk.strip()
        if chunk:
            chunks.append(chunk)
        start = end - overlap if end < len(text) else len(text)
    return chunks


def parse_pdf(file_path: str | Path) -> tuple[str, list[dict]]:
    """
    Parse PDF with full debug logging: per-page progress, time, ETA.
    """
    if fitz is None:
        raise PDFParseError("PyMuPDF not installed. Run: pip install pymupdf")

    path = Path(file_path)
    if not path.exists():
        raise PDFParseError(f"File not found: {file_path}")
    if path.suffix.lower() != ".pdf":
        raise PDFParseError("File must be a PDF")

    file_size_mb = path.stat().st_size / (1024 * 1024)

    _log("")
    _log("=" * 60)
    _log("PARSING STAGE")
    _log("=" * 60)
    _log(f"File: {path.name} ({file_size_mb:.2f} MB)")

    try:
        doc = fitz.open(path)
        total_pages = len(doc)
        doc.close()
    except Exception as e:
        raise PDFParseError(f"Could not open PDF: {e}") from e

    _log(f"Total pages: {total_pages}")
    _log("")

    # Extract pages (with optional parallelism for large PDFs)
    page_texts = [""] * total_pages
    parse_times: list[float] = []

    for page_num in range(total_pages):
        t0 = time.perf_counter()
        try:
            doc = fitz.open(path)
            page = doc[page_num]
            text = page.get_text()
            doc.close()
            page_texts[page_num] = text or ""
        except Exception as e:
            page_texts[page_num] = f"[Error: {e}]"

        elapsed = time.perf_counter() - t0
        parse_times.append(elapsed)
        avg = sum(parse_times) / len(parse_times)
        remaining = total_pages - (page_num + 1)
        eta_sec = avg * remaining if remaining > 0 else 0

        _log(f"Parsing page {page_num + 1} / {total_pages} | "
             f"Time: {elapsed:.2f}s | Avg: {avg:.2f}s | ETA: {eta_sec:.1f}s")

    total_parse = sum(parse_times)
    _log("")
    _log(f"Parsing complete: {total_parse:.2f}s total")

    raw_text = "\n".join(page_texts)
    full_text = _clean_text(raw_text, page_texts)

    if not full_text:
        raise PDFParseError("No text extracted from PDF")

    # CHUNKING STAGE
    _log("")
    _log("=" * 60)
    _log("CHUNKING STAGE")
    _log("=" * 60)
    _log("Creating chunks...")

    chunks_raw = _chunk_text(full_text)
    total_chars = sum(len(c) for c in chunks_raw)
    avg_chunk = total_chars / len(chunks_raw) if chunks_raw else 0

    _log(f"Total chunks created: {len(chunks_raw)}")
    _log(f"Average chunk size: {avg_chunk:.0f} chars")
    _log("")

    chunks = []
    current_pos = 0
    for i, c in enumerate(chunks_raw):
        start = full_text.find(c, current_pos)
        if start == -1:
            start = current_pos
        end = start + len(c)
        chunks.append({
            "text": c,
            "chunk_index": i,
            "start_char": start,
            "end_char": end,
        })
        current_pos = end

    return full_text, chunks


def get_page_count(file_path: str | Path) -> int:
    if fitz is None:
        return 0
    try:
        doc = fitz.open(file_path)
        n = len(doc)
        doc.close()
        return n
    except Exception:
        return 0
