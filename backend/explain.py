"""
Phase 4: per-file AI explanation (right panel "AI explanation" + summary).

Deliberately separate from chat.py's retrieval-based Q&A: this always sends
the *whole* selected file straight to the LLM, no retrieval involved. The
point here is summarizing exactly the file the user clicked on -- running
it through semantic retrieval first would risk the model only seeing the
chunks retrieval ranked "most relevant" to a generic "explain this file"
query, rather than the actual whole file.
"""
from config import GROQ_MODEL_NAME

EXPLAIN_SYSTEM_PROMPT = """You are a code assistant. You'll be shown the full contents of one \
source file from a codebase. Write a concise explanation for a developer seeing this file for \
the first time: what it's responsible for, its main exported functions/classes, and how it \
likely fits into a larger project. Plain prose, not a line-by-line walkthrough. Keep it under \
~150 words."""

# Rough guard against extremely large files blowing the context window or
# the Groq free-tier's token limits. Long files get truncated with a note
# rather than silently failing.
MAX_FILE_CHARS = 12000


def explain_file(file_path: str, language: str, content: str) -> str:
    truncated = content[:MAX_FILE_CHARS]
    note = "" if len(content) <= MAX_FILE_CHARS else "\n\n(...file truncated for length...)"
    prompt = f"File: {file_path}\n\n```{language}\n{truncated}{note}\n```"

    # Reuse chat.py's client singleton + GROQ_API_KEY validation rather than
    # duplicating that logic here.
    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": EXPLAIN_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    return response.choices[0].message.content
