"""
PDF Intelligence - Fully offline. sentence-transformers + llama-cpp-python. No Ollama.
"""

import gc
import shutil
import sys
import threading
import time
import traceback
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import UPLOADS_DIR, BASE_DIR
from app.embeddings import get_embeddings_batch, EmbeddingError
from app.pdf_parser import parse_pdf, PDFParseError
from app.rag_engine import query as rag_query
from app.summarizer import generate_summary
from app.vector_store import VectorStore, VectorStoreError, get_file_hash

sys.stdout.reconfigure(line_buffering=True) if hasattr(sys.stdout, "reconfigure") else None

_indexing_lock = threading.Lock()
_indexing_in_progress = False
_current_vector_store = None
_current_summary = ""
_current_filename = ""


def _log(msg: str) -> None:
    print(msg, flush=True)


app = FastAPI(title="PDF Intelligence", version="4.0.0")
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    tb = traceback.format_exc()
    _log("")
    _log("=" * 60)
    _log("UNHANDLED EXCEPTION (caught by global handler)")
    _log("=" * 60)
    _log(tb)
    _log("=" * 60)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc),
            "detail": "An error occurred. Server remains running.",
        },
    )


@app.middleware("http")
async def catch_all_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        tb = traceback.format_exc()
        _log("MIDDLEWARE CAUGHT EXCEPTION:")
        _log(tb)
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e), "detail": "Request failed. Server remains running."},
        )


def _process_pdf(save_path: Path, safe_name: str) -> dict:
    global _indexing_in_progress
    _log("Upload received.")
    try:
        file_hash = get_file_hash(save_path)
    except Exception as e:
        return {"success": False, "error": str(e), "detail": "Could not read file."}
    _log(f"File hash: {file_hash[:16]}...")

    if not _indexing_lock.acquire(blocking=False):
        return {
            "success": False,
            "error": "Processing already running.",
            "detail": "Another upload is being processed. Please wait.",
        }

    try:
        _indexing_in_progress = True
        try:
            return _process_pdf_inner(save_path, safe_name, file_hash)
        finally:
            _indexing_in_progress = False
            gc.collect()
    finally:
        _indexing_lock.release()
        _log(">>> READY: You can now upload a PDF <<<")


def _process_pdf_inner(save_path: Path, safe_name: str, file_hash: str) -> dict:
    start_total = time.perf_counter()
    try:
        _log("Starting full pipeline (parse → chunk → embed → store).")
        t0 = time.perf_counter()
        full_text, chunks = parse_pdf(save_path)
        timings_parse = time.perf_counter() - t0
        _log(f"Total chunks: {len(chunks)}")

        if not chunks:
            raise PDFParseError("No text extracted from PDF")

        texts = [c["text"] for c in chunks]
        t0 = time.perf_counter()
        embeddings = get_embeddings_batch(texts)
        timings_embed = time.perf_counter() - t0
        _log(f"Embedding time: {timings_embed:.2f}s")

        valid = [(c, e) for c, e in zip(chunks, embeddings) if e]
        if not valid:
            raise EmbeddingError("Failed to generate embeddings")
        chunks, embeddings = zip(*valid)
        chunks = list(chunks)
        embeddings = list(embeddings)

        t0 = time.perf_counter()
        summary = generate_summary(full_text)
        timings_summary = time.perf_counter() - t0

        store = VectorStore()
        store.build(chunks, embeddings, file_hash, filename=safe_name, summary=summary)

        del full_text, texts, valid
        gc.collect()

        elapsed = time.perf_counter() - start_total
        _log(f"Index created. Total: {elapsed:.2f}s. Ready.")

        return {
            "success": True,
            "filename": safe_name,
            "chunks": store.chunk_count,
            "summary": summary,
            "cached": False,
            "message": "Index created.",
            "processing_time_sec": round(elapsed, 2),
            "store": store,
        }
    except Exception as e:
        _log(f"Pipeline error: {e}")
        raise


@app.on_event("startup")
async def startup_event():
    _log("PDF Intelligence starting.")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    try:
        return templates.TemplateResponse("index.html", {"request": request})
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/health")
async def health():
    try:
        return JSONResponse({"status": "running"})
    except Exception:
        return JSONResponse({"status": "running"})


@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    global _current_vector_store, _current_summary, _current_filename

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        return JSONResponse(
            status_code=400,
            content={"success": False, "error": "Only PDF files accepted"},
        )

    try:
        safe_name = Path(file.filename).name
        save_path = UPLOADS_DIR / safe_name
        with open(save_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        result = _process_pdf(save_path, safe_name)

        if not result.get("success"):
            return JSONResponse(
                status_code=409 if "already running" in str(result.get("error", "")).lower() else 400,
                content=result,
            )

        _current_vector_store = result["store"]
        _current_summary = result.get("summary", "")
        _current_filename = safe_name

        return JSONResponse({
            "success": True,
            "filename": result["filename"],
            "chunks": result["chunks"],
            "summary": result["summary"],
            "cached": result.get("cached", False),
            "message": result.get("message", ""),
            "processing_time_sec": result.get("processing_time_sec", 0),
            "stages": ["parsing", "chunking", "embedding", "indexing", "ready"],
        })

    except PDFParseError as e:
        return JSONResponse(status_code=400, content={"success": False, "error": str(e)})
    except EmbeddingError as e:
        return JSONResponse(status_code=503, content={"success": False, "error": str(e)})
    except VectorStoreError as e:
        return JSONResponse(status_code=500, content={"success": False, "error": str(e)})
    except Exception as e:
        _log(f"Upload handler error: {e}")
        traceback.print_exc()
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e), "detail": "Upload failed. Server remains running."},
        )


@app.post("/query")
async def ask_question(question: str = Form(...)):
    global _current_vector_store
    if not _current_vector_store:
        return JSONResponse({"success": False, "answer": "Please upload a PDF first."}, status_code=400)
    try:
        answer = rag_query(question.strip(), _current_vector_store)
        return JSONResponse({"success": True, "answer": answer})
    except Exception as e:
        return JSONResponse({"success": False, "answer": str(e)}, status_code=500)


@app.get("/status")
async def status():
    global _current_vector_store, _current_summary, _current_filename
    return JSONResponse({
        "has_document": _current_vector_store is not None,
        "filename": _current_filename or None,
        "chunks": _current_vector_store.chunk_count if _current_vector_store else 0,
        "summary": _current_summary or None,
    })


def run():
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    run()
