"""
Phase 3, part A: retrieval accuracy — does the correct chunk actually show
up in the top-K results? This needs no LLM at all, so it's fully testable
without any API key.

Target codebase: CodeLense's own backend/ folder. Using the project you
just built (rather than a toy example) means the test questions in
test_questions.json are ones you can sanity-check the "correct" answer to
yourself, which is exactly the point of writing your own eval set.

Compares two variants along each of two axes:
  - top_k:            3, 5, 8           (retrieval breadth)
  - chunk granularity: fine vs coarse   (methods as separate chunks vs
                                          whole class as one chunk)

Usage:
    cd backend && python ../eval/retrieval_eval.py
"""
import json
import sys
from pathlib import Path

# Run this from backend/ so its sibling modules import cleanly, same
# pattern as _smoke_test.py.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from chunker import chunk_project  # noqa: E402
from embeddings import index_chunks, retrieve  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
QUESTIONS_PATH = Path(__file__).resolve().parent / "test_questions.json"

TOP_K_VALUES = [3, 5, 8]
GRANULARITIES = {
    "fine (methods split out)": True,
    "coarse (whole class = 1 chunk)": False,
}


def load_questions():
    return json.loads(QUESTIONS_PATH.read_text())


def index_backend(split_methods: bool, project_id: str) -> int:
    files = sorted(BACKEND_DIR.glob("*.py"))
    files = [f for f in files if f.name != "_smoke_test.py"]
    chunks = chunk_project(files, BACKEND_DIR, split_methods=split_methods)
    return index_chunks(project_id, chunks)


def check_hit(question: dict, results: list) -> tuple:
    """Returns (file_hit, symbol_hit) booleans for one question's results."""
    file_hit = False
    symbol_hit = False
    for r in results:
        m = r["metadata"]
        if m["file_path"] == question["expected_file"]:
            file_hit = True
            expected_symbol = question.get("expected_symbol")
            if expected_symbol is None:
                symbol_hit = True  # no specific symbol required, file match is enough
            elif expected_symbol in (m.get("function_name"), m.get("class_name")):
                symbol_hit = True
    return file_hit, symbol_hit


def run():
    questions = load_questions()
    print(f"Loaded {len(questions)} test questions.\n")

    rows = []
    for granularity_label, split_methods in GRANULARITIES.items():
        project_id = f"eval_{'fine' if split_methods else 'coarse'}"
        n_chunks = index_backend(split_methods, project_id)
        print(f"[{granularity_label}] indexed {n_chunks} chunks")

        for top_k in TOP_K_VALUES:
            file_hits = 0
            symbol_hits = 0
            for q in questions:
                results = retrieve(project_id, q["question"], top_k=top_k)
                file_hit, symbol_hit = check_hit(q, results)
                file_hits += file_hit
                symbol_hits += symbol_hit

            n = len(questions)
            rows.append({
                "granularity": granularity_label,
                "top_k": top_k,
                "chunks_indexed": n_chunks,
                "file_accuracy": file_hits / n,
                "symbol_accuracy": symbol_hits / n,
            })

    print("\n" + "=" * 78)
    print(f"{'granularity':<32} {'top_k':>5} {'chunks':>7} {'file acc':>9} {'symbol acc':>11}")
    print("-" * 78)
    for r in rows:
        print(
            f"{r['granularity']:<32} {r['top_k']:>5} {r['chunks_indexed']:>7} "
            f"{r['file_accuracy']:>8.0%} {r['symbol_accuracy']:>10.0%}"
        )
    print("=" * 78)

    best = max(rows, key=lambda r: (r["symbol_accuracy"], r["file_accuracy"]))
    print(
        f"\nBest by symbol accuracy: {best['granularity']}, top_k={best['top_k']} "
        f"({best['symbol_accuracy']:.0%} symbol, {best['file_accuracy']:.0%} file)"
    )

    return rows


if __name__ == "__main__":
    run()
