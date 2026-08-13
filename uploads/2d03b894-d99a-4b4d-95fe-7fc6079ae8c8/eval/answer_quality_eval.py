"""
Phase 3, part B: answer quality scoring via LLM-as-judge.

Generates a real answer for each test question (by calling your existing
chat.answer_question — whatever LLM provider you've already got working
there, unchanged), then scores it against the reference_answer using a
separate judge call.

The judge call is written directly against Groq's OpenAI-compatible API
(openai SDK pointed at Groq's base_url) rather than assuming anything about
your chat.py -- that way this works regardless of how chat.py itself calls
Groq internally. Adjust JUDGE_MODEL below if needed; check
https://console.groq.com/docs/models for current model names.

Requires GROQ_API_KEY in your .env (same one chat.py uses).

Usage:
    cd backend && python ../eval/answer_quality_eval.py [--limit N]
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from chat import answer_question  # noqa: E402
from chunker import chunk_project  # noqa: E402
from embeddings import index_chunks  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
QUESTIONS_PATH = Path(__file__).resolve().parent / "test_questions.json"
PROJECT_ID = "eval_quality"

JUDGE_MODEL = os.getenv("GROQ_JUDGE_MODEL", "llama-3.3-70b-versatile")

JUDGE_SYSTEM_PROMPT = """You are grading an AI codebase assistant's answer against a reference answer.

Score the candidate answer on two 1-5 scales:
- correctness: does it convey the same technical facts as the reference answer? (5 = fully \
correct and complete, 1 = wrong or contradicts the reference)
- groundedness: does it cite a specific file (and ideally function/class), consistent with \
the reference answer's citation, rather than answering vaguely or from general knowledge? \
(5 = precise citation matching the reference, 1 = no citation or clearly wrong one)

Respond with ONLY a JSON object, no other text: {"correctness": <1-5>, "groundedness": <1-5>, "notes": "<one short sentence>"}
"""


def get_judge_client():
    from openai import OpenAI

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY not found in environment/.env -- the judge call needs it "
            "(same key your chat.py already uses)."
        )
    return OpenAI(api_key=api_key, base_url="https://api.groq.com/openai/v1")


def judge(client, question: str, reference_answer: str, candidate_answer: str) -> dict:
    user_prompt = (
        f"Question: {question}\n\n"
        f"Reference answer: {reference_answer}\n\n"
        f"Candidate answer: {candidate_answer}"
    )
    resp = client.chat.completions.create(
        model=JUDGE_MODEL,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0,
    )
    raw = resp.choices[0].message.content.strip()
    # Judge models occasionally wrap JSON in a code fence despite instructions.
    raw = raw.strip("`").removeprefix("json").strip()
    return json.loads(raw)


def ensure_index():
    files = sorted(BACKEND_DIR.glob("*.py"))
    files = [f for f in files if f.name != "_smoke_test.py"]
    chunks = chunk_project(files, BACKEND_DIR)
    n = index_chunks(PROJECT_ID, chunks)
    print(f"Indexed {n} chunks for evaluation.\n")


def run(limit: int | None = None):
    questions = json.loads(QUESTIONS_PATH.read_text())
    if limit:
        questions = questions[:limit]

    ensure_index()
    client = get_judge_client()

    results = []
    for q in questions:
        answer_result = answer_question(PROJECT_ID, q["question"])
        candidate = answer_result["answer"]
        try:
            scores = judge(client, q["question"], q["reference_answer"], candidate)
        except Exception as exc:
            print(f"[{q['id']}] judge call failed: {exc}")
            continue

        results.append({"id": q["id"], "question": q["question"], **scores})
        print(
            f"[{q['id']}] correctness={scores['correctness']} "
            f"groundedness={scores['groundedness']} — {scores.get('notes', '')}"
        )

    if not results:
        print("No results scored.")
        return results

    avg_correctness = sum(r["correctness"] for r in results) / len(results)
    avg_groundedness = sum(r["groundedness"] for r in results) / len(results)
    print("\n" + "=" * 60)
    print(f"Scored {len(results)}/{len(questions)} questions")
    print(f"Average correctness:  {avg_correctness:.2f} / 5")
    print(f"Average groundedness: {avg_groundedness:.2f} / 5")
    print("=" * 60)

    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="Only score the first N questions")
    args = parser.parse_args()
    run(limit=args.limit)
