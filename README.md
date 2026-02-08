# PDF Intelligence Application

Fully **offline** PDF Q&A system for 100+ page documents. Uses **sentence-transformers** (embeddings), **llama-cpp-python** (LLM), in-memory vector store, and PyMuPDF. No Ollama, no external APIs.

## Features

- Parse 100+ page PDFs: manuals, docs, technical specs
- Chunking: 600 tokens (~2400 chars), 100-token overlap
- Embeddings: **all-MiniLM-L6-v2** (sentence-transformers), CPU-optimized
- In-memory vector store with **cosine similarity**; top 3 chunks for answers
- LLM: **llama-cpp-python** with small GGUF model (temperature=0, max_tokens=500, n_ctx=2048)
- Processing: Parsing → Chunking → Embedding → Indexing → Ready
- Auto-load test.pdf at startup (if present)
- Headers/footers and boilerplate removal
- Strict context-only answers; re-upload same PDF replaces previous embeddings safely

## Architecture

```
app/
├── config.py      # Chunk 600/100 (chars ~2400/400), models path
├── pdf_parser.py  # PyMuPDF, headers/footers removal
├── embeddings.py  # sentence-transformers (all-MiniLM-L6-v2)
├── vector_store.py # In-memory only, cosine similarity, top 3
├── rag_engine.py  # llama-cpp-python, strict prompt
├── summarizer.py  # llama-cpp-python, executive summary
└── main.py        # FastAPI, no health polling, global exception handler
```

## Prerequisites

- Python 3.10+
- **No Ollama.** Place a small GGUF model in the `models/` folder (e.g. `models/model.gguf`). Set `LLM_MODEL_PATH` if using another path.

## Installation

```powershell
cd "d:\PDF Intelligence System"
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

**LLM (optional):** `llama-cpp-python` is not in requirements because it often fails to build on Windows without Visual Studio. The app runs without it: you can upload PDFs, index them, and use embeddings. For Q&A and summary, install the LLM manually (try the pre-built wheel first):

```powershell
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

If that still builds from source and fails, you'll need Visual Studio Build Tools or use WSL/Linux. Without the LLM, query/summary will show an install instruction instead of answers.

## Run (Windows)

```powershell
python run.py
```

Open **http://localhost:8000**

## Model

- **Embeddings:** `all-MiniLM-L6-v2` is downloaded automatically by sentence-transformers on first run.
- **LLM:** Put a GGUF model file at `models/model.gguf` (or set env `LLM_MODEL_PATH`). Small CPU-friendly models (e.g. TinyLlama, Phi-2, or similar GGUF) work well.

## Auto-load test.pdf

Place `test.pdf` in the project root. At startup, the app will index it in the background and make it available for Q&A.

## Logging

- Page parsing progress, total chunks, embedding time, ready message
- Memory cleanup (gc.collect) after indexing

## UI

- Upload panel with drag & drop
- Progress stages: Parsing → Chunking → Embedding → Indexing → Ready
- Summary panel, chat panel (scrollable)
- No /health polling; status badge shows "Ready"

## License

MIT
