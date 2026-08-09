"""
Phase 5, feature 3: API endpoint extraction.

Different problem shape from explain.py/analyze.py/readme_gen.py: finding
route definitions is a *pattern-matching* problem with an exact right
answer -- a decorator or route-registration call either is or isn't in the
source -- not something to leave entirely to LLM inference. Two things
drove this design:

1. chunker.py's AST chunking deliberately walks to the function_definition
   node itself, not its parent decorated_definition, so a route decorator
   line (e.g. `@app.post("/analyze")`) is never included in that
   function's stored chunk -- confirmed by inspecting CodeLense's own
   indexed chunks for main.py. That's the right call for chat/retrieval
   (a decorator isn't part of "what this function does"), but it means
   chunk-based retrieval would silently miss every route path string,
   since the path lives on the decorator line, never in the chunk body.
2. An LLM asked to "find all the API endpoints" over a large prompt can
   both miss real ones and hallucinate ones that don't exist. Regex over
   raw source is exhaustive within its patterns and can't invent a match
   that isn't literally there.

So: regex does the finding (deterministic, zero hallucination risk on
*whether* a route exists), and the LLM is only used afterward, in a single
batched call, to write a one-line description per endpoint from its
handler's name and signature -- a much smaller, lower-stakes task than
"find every route."
"""
import json
import re

from chunker import chunk_file
from config import GROQ_MODEL_NAME, SUPPORTED_LANGUAGES, UPLOAD_DIR
from upload import list_source_files

HTTP_METHODS = "get|post|put|patch|delete"

# FastAPI/Flask-style: @app.get("/path") / @router.post('/path')
PY_ROUTE_RE = re.compile(
    rf'@\s*\w+\.(?P<method>{HTTP_METHODS})\(\s*["\'](?P<path>[^"\']*)["\']', re.IGNORECASE
)
# Express-style: app.get('/path', ...) / router.post("/path", ...)
JS_ROUTE_RE = re.compile(
    rf'\b\w+\.(?P<method>{HTTP_METHODS})\(\s*[`"\'](?P<path>[^`"\']*)[`"\']', re.IGNORECASE
)

DESCRIBE_SYSTEM_PROMPT = """You are a precise technical writer. You'll be given a numbered \
list of API endpoints found via static analysis of a codebase, each with its HTTP method, \
path, source file, and handler function name/signature where available.

Respond with ONLY a JSON array of strings (no commentary, no markdown fences), one string per \
endpoint IN THE SAME ORDER as the input list. Each string is a short description (under 12 \
words) of what that endpoint does, based only on the path/method/handler info given -- don't \
invent behavior you have no evidence for."""


def _handler_name_after(lines: list[str], decorator_line_idx: int) -> str | None:
    """Python only: the decorator sits on its own line above the handler,
    so the handler name is on the next 'def'/'async def' line."""
    for line in lines[decorator_line_idx + 1: decorator_line_idx + 4]:
        m = re.search(r"\bdef\s+(\w+)", line)
        if m:
            return m.group(1)
    return None


def _extract_from_file(rel_path: str, language: str, content: str) -> list[dict]:
    lines = content.splitlines()
    found: list[dict] = []

    if language == "python":
        for i, line in enumerate(lines):
            m = PY_ROUTE_RE.search(line)
            if m:
                found.append({
                    "method": m.group("method").upper(),
                    "path": m.group("path"),
                    "file_path": rel_path,
                    "line": i + 1,
                    "handler": _handler_name_after(lines, i),
                })
    elif language in ("javascript", "typescript", "tsx"):
        for i, line in enumerate(lines):
            m = JS_ROUTE_RE.search(line)
            if m:
                found.append({
                    "method": m.group("method").upper(),
                    "path": m.group("path"),
                    "file_path": rel_path,
                    "line": i + 1,
                    "handler": None,
                })
    return found


def _describe_endpoints(project_id: str, endpoints: list[dict]) -> list[dict]:
    """Batch all endpoints into a single LLM call for descriptions, rather
    than one call per endpoint -- friendlier to Groq's free-tier rate
    limits and much faster for projects with many routes."""
    if not endpoints:
        return endpoints

    project_dir = UPLOAD_DIR / project_id
    lines = []
    for i, ep in enumerate(endpoints):
        signature = ""
        if ep["handler"]:
            try:
                file_chunks = chunk_file(project_dir / ep["file_path"], project_dir)
                match = next((c for c in file_chunks if c.function_name == ep["handler"]), None)
                if match and match.code.strip():
                    signature = match.code.strip().splitlines()[0]
            except OSError:
                pass
        lines.append(
            f'{i}. {ep["method"]} {ep["path"]} (file: {ep["file_path"]}, '
            f'handler: {ep["handler"] or "n/a"}) {signature}'
        )

    prompt = "Endpoints found via static analysis:\n\n" + "\n".join(lines)

    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": DESCRIBE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    try:
        descriptions = json.loads(raw)
        if not isinstance(descriptions, list) or len(descriptions) != len(endpoints):
            raise ValueError("description count didn't match endpoint count")
    except (json.JSONDecodeError, ValueError):
        # Degrade gracefully -- the endpoints themselves are still correct
        # (they came from regex, not the LLM), just leave descriptions
        # blank rather than failing the whole request over a formatting slip.
        descriptions = [None] * len(endpoints)

    for ep, desc in zip(endpoints, descriptions):
        ep["description"] = desc if isinstance(desc, str) else None
    return endpoints


def get_endpoints(project_id: str) -> list[dict]:
    files = list_source_files(project_id)  # raises 404 if project missing
    project_dir = UPLOAD_DIR / project_id

    all_endpoints: list[dict] = []
    for f in files:
        language = SUPPORTED_LANGUAGES.get(f.suffix.lower())
        if language is None:
            continue
        try:
            content = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel_path = str(f.relative_to(project_dir))
        all_endpoints.extend(_extract_from_file(rel_path, language, content))

    all_endpoints.sort(key=lambda e: (e["file_path"], e["line"]))
    return _describe_endpoints(project_id, all_endpoints)
