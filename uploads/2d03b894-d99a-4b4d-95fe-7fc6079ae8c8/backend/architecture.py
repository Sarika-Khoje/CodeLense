"""
Phase 5, feature 4: architecture explanation.

Reuses readme_gen.py's structural outline (every file's function/class
signatures, no full source) but adds one more grounded signal on top: a
per-file *local import map*, extracted via regex, showing which project
files actually import which other project files. Without this, an LLM
asked to "explain the architecture" from file/function names alone would
be guessing at how modules relate to each other -- the import map gives it
a real, detected dependency graph to describe instead of inferring one
from naming conventions.
"""
import re
from pathlib import Path

from config import GROQ_MODEL_NAME, SUPPORTED_LANGUAGES, UPLOAD_DIR
from readme_gen import build_project_overview
from upload import list_source_files

# Python: `from foo import x` / `from foo.bar import x` / `import foo`
PY_IMPORT_RE = re.compile(r"^\s*(?:from\s+(\S+)\s+import|import\s+(\S+))", re.MULTILINE)
# JS/TS: `import ... from './foo'` or `require('./foo')` -- only relative
# (local) paths are useful here; bare package names (react, express, ...)
# aren't part of this project's own architecture.
JS_IMPORT_RE = re.compile(r"""(?:import\s+.*?\s+from\s+|require\()\s*['"](\.[^'"]+)['"]""")

ARCHITECTURE_SYSTEM_PROMPT = """You are a senior software engineer explaining a codebase's \
architecture to a new developer joining the project. You'll be given two things: (1) a \
structural outline of every file's functions/classes, and (2) a per-file local import map \
showing which project files actually import which other project files (detected via static \
analysis, not inferred).

Write a concise architecture explanation covering:
- The overall shape of the system (e.g. layered, client-server, pipeline, plugin-based) based \
on what the outline and import map actually show
- The likely entry point(s), if identifiable from the outline
- How the major modules depend on and call into each other -- base this specifically on the \
import map given, don't invent relationships it doesn't show
- Any design pattern evident from the structure

Keep it to 200-300 words of plain prose in short paragraphs, not just a bulleted list. Do not \
invent components, files, or relationships you have no evidence for in the outline or import \
map -- if the import map is empty or sparse, say the architecture is hard to infer from \
imports alone rather than guessing.
"""

MAX_PROMPT_CHARS = 10000


def _local_import_map(project_id: str) -> str:
    """One line per file that has detected local imports, e.g.
    'main.py imports: auth, config'. Files with no local imports are
    omitted rather than padding the map with noise."""
    files = list_source_files(project_id)
    project_dir = UPLOAD_DIR / project_id
    local_stems = {f.stem for f in files}

    lines: list[str] = []
    for f in sorted(files):
        rel_path = str(f.relative_to(project_dir))
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        language = SUPPORTED_LANGUAGES.get(f.suffix.lower())
        imports: set[str] = set()

        if language == "python":
            for m in PY_IMPORT_RE.finditer(text):
                module = (m.group(1) or m.group(2) or "").split(".")[0]
                if module and module in local_stems and module != f.stem:
                    imports.add(module)
        elif language in ("javascript", "typescript", "tsx"):
            for m in JS_IMPORT_RE.finditer(text):
                name = Path(m.group(1)).stem
                if name and name in local_stems and name != f.stem:
                    imports.add(name)

        if imports:
            lines.append(f"{rel_path} imports: {', '.join(sorted(imports))}")

    return "\n".join(lines) if lines else "(no local inter-file imports detected)"


def generate_architecture_explanation(project_id: str) -> str:
    overview = build_project_overview(project_id, max_chars=6000)
    import_map = _local_import_map(project_id)

    prompt = (
        f"Structural outline:\n\n{overview}\n\n"
        f"Local import/dependency map:\n\n{import_map}\n\n"
        "Explain this project's architecture."
    )
    if len(prompt) > MAX_PROMPT_CHARS:
        prompt = prompt[:MAX_PROMPT_CHARS] + "\n...(truncated)..."

    # Reuse chat.py's client singleton + GROQ_API_KEY validation.
    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": ARCHITECTURE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    return response.choices[0].message.content
