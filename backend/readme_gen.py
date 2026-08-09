"""
Phase 5, feature 1: README generation.

Different problem shape from chat.py (retrieval-grounded Q&A) and
explain.py (whole-file explanation): a README needs a *broad* view across
every file in the project, not the narrow top-K similarity search chat.py
uses. A vague query like "write a README" has no single good embedding
match, so retrieval would return an arbitrary handful of chunks instead of
a representative picture of the whole codebase.

Instead, we build a lightweight *structural outline* (every file, its
language, and the signature line of every function/class in it -- not
full source) from the same tree-sitter chunking Phase 1 already does, and
send that outline to the LLM. This keeps the prompt small regardless of
project size, while still giving the model real, ungeneralized structure
to draw on instead of guessing a generic README from the project name.
"""
from pathlib import Path

from chunker import CodeChunk, chunk_file
from config import GROQ_MODEL_NAME, UPLOAD_DIR
from upload import list_source_files

README_SYSTEM_PROMPT = """You are a senior software engineer writing a professional README.md \
for a codebase, based on a structural outline of its files, classes, and functions (not full \
source code). Follow these rules strictly:
1. Infer the project's purpose and key features from the file, class, and function names shown \
-- do not invent functionality you can't see evidence of.
2. Include a short project description, a "Project structure" section reflecting the actual \
files shown, and a "Key components" section briefly describing the most important files/modules.
3. If you can reasonably infer setup/run instructions from the file structure (e.g. a \
requirements.txt, package.json, or an obvious entry point file), include a brief "Setup" \
section; otherwise omit that section rather than guessing at commands.
4. Do not invent specific shell commands, environment variables, or dependency versions you \
have no evidence for.
5. Output valid Markdown only -- no commentary before or after the README content itself.
"""

# Keeps the prompt bounded regardless of project size -- large projects get
# a truncated outline rather than blowing past Groq's free-tier context/
# token limits.
MAX_OVERVIEW_CHARS = 8000


def _chunk_signature(chunk: CodeChunk) -> str:
    """The chunk's first line (the def/class line itself) as a lightweight
    signature, without pulling in the whole function body."""
    first_line = chunk.code.strip().splitlines()[0] if chunk.code.strip() else ""
    return first_line.rstrip(":").strip()


def build_project_overview(project_id: str, max_chars: int = MAX_OVERVIEW_CHARS) -> str:
    """Build a per-file outline: file path + language + every function/class
    signature in it, sorted by line number. No full source is included."""
    files = list_source_files(project_id)
    project_dir = UPLOAD_DIR / project_id

    chunks_by_file: dict[str, list[CodeChunk]] = {}
    for f in files:
        for c in chunk_file(f, project_dir):
            chunks_by_file.setdefault(c.file_path, []).append(c)

    lines: list[str] = []
    for file_path in sorted(chunks_by_file):
        file_chunks = sorted(chunks_by_file[file_path], key=lambda c: c.start_line)
        lines.append(f"### {file_path} ({file_chunks[0].language})")
        for c in file_chunks:
            sig = _chunk_signature(c)
            if sig:
                lines.append(f"- {sig}")
        lines.append("")

    overview = "\n".join(lines)
    if len(overview) > max_chars:
        overview = overview[:max_chars] + "\n...(outline truncated for length)..."
    return overview


def generate_readme(project_id: str) -> str:
    overview = build_project_overview(project_id)
    prompt = f"Project file/structure outline:\n\n{overview}\n\nWrite a README.md for this project."

    # Reuse chat.py's client singleton + GROQ_API_KEY validation.
    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": README_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    return response.choices[0].message.content
