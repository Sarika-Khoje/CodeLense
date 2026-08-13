"""
Retrieval-grounded chat: embed the question, pull top-K chunks, hand them
to an LLM (Groq's free-tier API) with a system prompt that forbids
answering outside the retrieved context.

Design choice worth remembering for the interview: the "grounding" isn't
just a prompt request, it's structural — we literally do not send the LLM
anything except the retrieved chunks + the question. It has no other way
to answer, so if the chunks don't contain the answer, refusing/saying so
is the *only* honest option available to it (short of hallucinating).
"""
from typing import List

from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL_NAME
from embeddings import retrieve

SYSTEM_PROMPT = """You are a code assistant answering questions about a specific codebase.

Rules you must follow strictly:
1. Answer ONLY using the code chunks provided below. Do not use outside knowledge of \
libraries/frameworks beyond what's needed to read the given code, and do not guess at \
code you were not shown.
2. For every factual claim about the codebase, cite the file path and line numbers it \
came from, e.g. (see backend/chat.py:12-30).
3. If the provided chunks do not contain enough information to answer the question, say \
so plainly instead of guessing ("The retrieved code doesn't show how X is handled").
4. Be concise and technical. Assume the reader is a developer looking at this codebase.
"""


def _build_context(chunks: List[dict]) -> str:
    if not chunks:
        return "(No relevant code chunks were retrieved.)"

    parts = []
    for c in chunks:
        m = c["metadata"]
        header = f"### {m['file_path']} (lines {m['start_line']}-{m['end_line']})"
        if m.get("function_name"):
            header += f" — function `{m['function_name']}`"
        if m.get("class_name"):
            header += f" — class `{m['class_name']}`"
        parts.append(f"{header}\n```{m['language']}\n{c['code']}\n```")
    return "\n\n".join(parts)


_client: Groq | None = None


def _get_client() -> Groq:
    global _client
    if _client is None:
        if not GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your .env file (see .env.example)."
            )
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def answer_question(project_id: str, question: str) -> dict:
    """Retrieve relevant chunks and ask the LLM to answer, grounded in them.
    Returns the answer text plus the raw sources used, so the frontend can
    render citations independently of whatever the model says inline."""
    chunks = retrieve(project_id, question)

    if not chunks:
        return {
            "answer": (
                "I couldn't find any indexed code for this project, or nothing "
                "relevant to this question. Make sure the project was uploaded "
                "and indexed successfully first."
            ),
            "sources": [],
        }

    context = _build_context(chunks)
    prompt = f"Question: {question}\n\nRetrieved code chunks:\n\n{context}"

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        # Most common causes at this point: GROQ_API_KEY is missing/invalid,
        # the free-tier rate limit was hit, or GROQ_MODEL_NAME doesn't match
        # a model your key has access to. Re-raise with that context instead
        # of letting a raw SDK exception bubble up unexplained -- this is
        # also what lets main.py's try/except return it as a CORS-safe
        # error the frontend can actually display.
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid and that "
            f"GROQ_MODEL_NAME ('{GROQ_MODEL_NAME}') is available to your key."
        ) from exc

    sources = [
        {
            "file_path": c["metadata"]["file_path"],
            "start_line": c["metadata"]["start_line"],
            "end_line": c["metadata"]["end_line"],
            "function_name": c["metadata"].get("function_name") or None,
            "class_name": c["metadata"].get("class_name") or None,
        }
        for c in chunks
    ]

    return {"answer": response.choices[0].message.content, "sources": sources}
