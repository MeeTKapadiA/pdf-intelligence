#!/usr/bin/env python3
"""
Run the PDF Intelligence Application.

Prerequisites:
1. pip install -r requirements.txt
2. Place a GGUF model at models/model.gguf (or set LLM_MODEL_PATH)

Then run: python run.py
Open http://localhost:8000
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000)
