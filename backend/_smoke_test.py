"""
Not part of the app — a throwaway script to sanity-check the pipeline
end-to-end without needing network access to HuggingFace or a real Groq
key. Mocks embed_texts (random vectors) and the Groq client call.
Run: python _smoke_test.py
"""
import shutil
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))

from chunker import chunk_project
from config import UPLOAD_DIR
from upload import list_source_files

PROJECT_ID = "smoketest0000"
project_dir = UPLOAD_DIR / PROJECT_ID
shutil.rmtree(project_dir, ignore_errors=True)
shutil.copytree("/tmp/testproj", project_dir)

# 1) chunking
files = list_source_files(PROJECT_ID)
print(f"[1] files found: {[str(f.relative_to(project_dir)) for f in files]}")
chunks = chunk_project(files, project_dir)
print(f"[1] chunks produced: {len(chunks)}")
for c in chunks:
    print(f"    - {c.file_path}:{c.start_line}-{c.end_line} "
          f"fn={c.function_name} cls={c.class_name}")
assert len(chunks) == 4, f"expected 4 chunks (add, Calculator, __init__, multiply), got {len(chunks)}"

# 2) embeddings + chroma (mock the actual embedding model — no network)
import numpy as np
import embeddings as emb_mod


def fake_embed_texts(texts):
    rng = np.random.default_rng(42)
    return [rng.random(384).tolist() for _ in texts]


with patch.object(emb_mod, "embed_texts", side_effect=fake_embed_texts):
    n = emb_mod.index_chunks(PROJECT_ID, chunks)
    print(f"[2] indexed {n} chunks into Chroma")
    assert n == 4

    assert emb_mod.project_has_index(PROJECT_ID)
    print("[2] project_has_index() == True, OK")

    results = emb_mod.retrieve(PROJECT_ID, "how does multiply work?", top_k=2)
    print(f"[2] retrieve() returned {len(results)} chunks")
    assert len(results) == 2
    for r in results:
        print(f"    - {r['metadata']['file_path']}:{r['metadata']['start_line']}"
              f"-{r['metadata']['end_line']} dist={r['distance']:.4f}")

# 3) chat.py context building + mocked Groq call
import chat as chat_mod


class FakeMessage:
    content = "The `multiply` method takes a and b, multiplies them, and appends the " \
              "result to self.history (see backend/app.py:14-17)."


class FakeChoice:
    message = FakeMessage()


class FakeResponse:
    choices = [FakeChoice()]


class FakeCompletions:
    def create(self, model, messages):
        assert messages[0]["content"] == chat_mod.SYSTEM_PROMPT
        assert "multiply" in messages[1]["content"]
        return FakeResponse()


class FakeChat:
    completions = FakeCompletions()


class FakeClient:
    chat = FakeChat()


with patch.object(emb_mod, "embed_texts", side_effect=fake_embed_texts), \
     patch.object(chat_mod, "_get_client", return_value=FakeClient()):
    result = chat_mod.answer_question(PROJECT_ID, "how does multiply work?")
    print(f"[3] answer: {result['answer']}")
    print(f"[3] sources: {result['sources']}")
    assert result["sources"], "expected non-empty sources"
    assert all("file_path" in s for s in result["sources"])

print("\nALL SMOKE TESTS PASSED")
