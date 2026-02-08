"""
Configuration - No Ollama. sentence-transformers + llama-cpp-python.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
MODELS_DIR = BASE_DIR / "models"

UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
MODELS_DIR.mkdir(parents=True, exist_ok=True)

# Chunking: 600 tokens (~2400 chars), 100 overlap (~400 chars)
CHUNK_SIZE = 2400
CHUNK_OVERLAP = 400

# Retrieval: top 3 chunks, cosine similarity
TOP_K_CHUNKS = 3
SIMILARITY_THRESHOLD = 0.0

# Embedding model (sentence-transformers)
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# LLM (llama-cpp-python)
LLM_MODEL_PATH = os.getenv("LLM_MODEL_PATH", str(MODELS_DIR / "model.gguf"))
LLM_TEMPERATURE = 0
LLM_MAX_TOKENS = 500
LLM_N_CTX = 2048
SUMMARY_MAX_TOKENS = 400

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
