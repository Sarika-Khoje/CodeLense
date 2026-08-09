"""
Phase 5, feature 2: bug / security issue detection for a single file.

Same shape as explain.py: the whole file goes to the LLM directly, no
retrieval -- a security scan needs to see everything in the file, not a
similarity-ranked subset of it.

The twist here is the output needs to be *structured* (severity, title,
line number) so the UI can render a real issue list instead of a paragraph
of prose. That means asking the LLM for JSON and, since nothing guarantees
an LLM actually returns valid JSON even when told to, handling the case
where it doesn't -- degrade gracefully into a single unstructured note
rather than failing the whole request over a formatting slip.
"""
import json

from config import GROQ_MODEL_NAME

ANALYZE_SYSTEM_PROMPT = """You are a security-focused code reviewer. You'll be shown the \
full contents of one source file. Identify concrete bugs and security issues you can see \
real evidence of in this code -- do not invent hypothetical issues unrelated to what's shown, \
and do not pad the list with minor style nitpicks if there's nothing substantive to report.

Respond with ONLY a JSON array (no markdown code fences, no commentary before or after) where \
each item is an object with exactly these keys:
  "severity": one of "high", "medium", "low"
  "title": a short issue name, a few words
  "description": 1-2 sentences explaining the issue and, if applicable, a concrete fix
  "line": the line number in the file where the issue starts (an integer), or null if it \
isn't tied to one specific line

If you find no real issues, respond with exactly: []
"""

MAX_FILE_CHARS = 12000
VALID_SEVERITIES = {"high", "medium", "low"}


def _parse_issues(raw: str) -> list[dict]:
    text = raw.strip()
    # Strip markdown code fences if the model added them despite instructions.
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        parsed = json.loads(text)
        if not isinstance(parsed, list):
            raise ValueError("expected a JSON array")
    except (json.JSONDecodeError, ValueError):
        # Degrade gracefully: surface the model's raw response as a single
        # low-severity note instead of erroring the whole feature out over
        # a formatting slip.
        return [{
            "severity": "low",
            "title": "Unstructured response from model",
            "description": text[:500],
            "line": None,
        }]

    normalized = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        severity = item.get("severity")
        line = item.get("line")
        normalized.append({
            "severity": severity if severity in VALID_SEVERITIES else "low",
            "title": str(item.get("title", "Untitled issue"))[:200],
            "description": str(item.get("description", ""))[:1000],
            "line": line if isinstance(line, int) else None,
        })
    return normalized


def find_issues(file_path: str, language: str, content: str) -> list[dict]:
    truncated = content[:MAX_FILE_CHARS]
    note = "" if len(content) <= MAX_FILE_CHARS else "\n\n(...file truncated for length...)"
    prompt = f"File: {file_path}\n\n```{language}\n{truncated}{note}\n```"

    # Reuse chat.py's client singleton + GROQ_API_KEY validation.
    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": ANALYZE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    return _parse_issues(response.choices[0].message.content)
