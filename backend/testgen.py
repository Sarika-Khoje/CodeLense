"""
Phase 5, feature 5 (final): unit test generation for a selected function.

Scoped to exactly one function/method chunk -- identified by file path +
line range, the same identity tree-sitter chunking already produces
everywhere else in the app -- rather than "generate tests for this whole
file." A narrowly-scoped prompt produces a focused, useful test; asking
for tests covering every function in a file at once tends to produce
shallow coverage of everything instead of real coverage of one thing, and
it also lets the person building this pick exactly the function they're
actually worried about.
"""
from pathlib import Path
from typing import Optional

from chunker import CodeChunk, chunk_file
from config import GROQ_MODEL_NAME, UPLOAD_DIR

TESTGEN_SYSTEM_PROMPT = """You are a senior software engineer writing unit tests. You'll be \
shown one function or method from a codebase, plus the language it's written in. Write a \
focused, runnable unit test for it using an idiomatic framework for that language (pytest for \
Python, Jest for JavaScript/TypeScript). Follow these rules:
1. Test the actual behavior shown in the code -- do not invent behavior that isn't there.
2. Include at least one normal-case test, and if there's an edge case visibly handled in the \
code (empty input, zero, negative numbers, an error path), include a test for that too.
3. If the function depends on state or objects you can't see (e.g. a database connection, a \
class defined elsewhere), add a short comment noting that dependency near the top of the test \
rather than inventing a mock that might not match the real interface.
4. Output only the test code inside a single fenced code block, correctly labeled with the \
language -- no commentary before or after.
"""

MAX_CODE_CHARS = 6000


def find_function_chunk(
    project_id: str, file_path: str, start_line: int, end_line: int
) -> Optional[CodeChunk]:
    """Re-chunk the target file and return the chunk matching this exact
    line range, or None if the file changed since the function list was
    fetched (e.g. re-uploaded) and that range no longer matches a chunk."""
    project_dir = UPLOAD_DIR / project_id
    target = project_dir / file_path
    if not target.is_file():
        return None

    for chunk in chunk_file(target, project_dir):
        if chunk.start_line == start_line and chunk.end_line == end_line:
            return chunk
    return None


def generate_unit_test(chunk: CodeChunk) -> str:
    name = chunk.function_name or chunk.class_name or "this code"
    code = chunk.code[:MAX_CODE_CHARS]
    prompt = f"File: {chunk.file_path}\nTarget: {name}\n\n```{chunk.language}\n{code}\n```"

    # Reuse chat.py's client singleton + GROQ_API_KEY validation.
    from chat import _get_client

    client = _get_client()
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": TESTGEN_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        )
    except Exception as exc:
        raise RuntimeError(
            f"Groq API call failed ({type(exc).__name__}: {exc}). "
            "Check that GROQ_API_KEY in your .env is valid."
        ) from exc

    return response.choices[0].message.content
