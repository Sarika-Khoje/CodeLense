"""
Central configuration for the AI Codebase Assistant (CodeLense) backend.

All values are either constants or loaded from environment variables via a
.env file (see .env.example). Nothing here is a hardcoded secret.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# --- Paths -------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
VECTOR_DB_DIR = BASE_DIR / "vector_db"

UPLOAD_DIR.mkdir(exist_ok=True)
VECTOR_DB_DIR.mkdir(exist_ok=True)

# --- Upload / extraction -------------------------------------------------
# Folders we never want to read source from: dependency trees, VCS internals,
# build artifacts. Keeping this as a set makes the "skip" check O(1).
IGNORED_DIRS = {
    "node_modules", "venv", ".venv", ".git", "build", "dist",
    "__pycache__", ".mypy_cache", ".pytest_cache", "dist-info",
    ".idea", ".vscode", "target", "vendor",
}

# Extension -> tree-sitter language name.
# Add more languages here later (e.g. ".go": "go") without touching chunker.py.
SUPPORTED_LANGUAGES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
}

MAX_UPLOAD_SIZE_MB = 50

# --- Embeddings ----------------------------------------------------------
# Local, free, no API key needed. Using fastembed (ONNX-based) rather than
# sentence-transformers: same idea (free local embeddings, 384-dim), but no
# torch dependency, so it's a much lighter install (~100MB vs 1-2GB+) with
# no GPU/CPU-build fuss. Good enough for code semantic search at this scale.
EMBEDDING_MODEL_NAME = "BAAI/bge-small-en-v1.5"

# --- Retrieval -------------------------------------------------------------
TOP_K = 5

# --- LLM (Groq free tier) -------------------------------------------------
# Groq's free tier serves open models (Llama, etc.) at very high inference
# speed. Using the official `groq` SDK, OpenAI-compatible chat.completions
# interface.
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL_NAME = os.getenv("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")

if not GROQ_API_KEY:
    # Don't crash at import time (e.g. during tests that mock the LLM call),
    # but every real chat request will fail loudly and clearly in chat.py.
    print(
        "[config] WARNING: GROQ_API_KEY is not set. "
        "Set it in a .env file (see .env.example) before calling /chat."
    )
