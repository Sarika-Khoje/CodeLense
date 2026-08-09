# Phase 3 — Evaluation

This is what turns "I built a demo" into "I built and measured a system" —
the difference matters most in an interview.

Target codebase for all 20 test questions: **CodeLense's own `backend/`
folder**. Using the project you just built (instead of a toy example) means
you can sanity-check every `reference_answer` in `test_questions.json`
yourself — you know exactly what `_is_safe_path` does because you read it
with me while we built it.

## Part A — Retrieval accuracy (no LLM needed)

```bash
cd backend
python ../eval/retrieval_eval.py
```

For each of the 20 questions, checks whether the expected file (and,
separately, the expected function/class) actually appears in the top-K
chunks retrieved from Chroma. Runs this across two axes to compare:

- **top_k**: 3, 5, 8
- **chunk granularity**: fine (methods indexed as separate chunks from
  their class, the current default) vs coarse (a whole class is one chunk)

No API key, no network call beyond the local embedding model — this is
pure retrieval, so it's the part to run first and iterate on.

## Part B — Answer quality (LLM-as-judge)

```bash
cd backend
python ../eval/answer_quality_eval.py          # all 20 questions
python ../eval/answer_quality_eval.py --limit 5  # just the first 5, faster
```

For each question: generates a real answer using your existing
`chat.answer_question` (whatever LLM you've already got wired up there —
unchanged), then scores it against `reference_answer` on two 1-5 scales
using a separate judge call:
- **correctness** — same technical facts as the reference answer?
- **groundedness** — cites the right file/function, or vague/uncited?

The judge call is written directly against Groq's OpenAI-compatible API
(needs `GROQ_API_KEY` in `.env`) — this is independent of whatever
`chat.py` itself does, so it works whether or not your chat.py's internals
match this exactly. If your chat.py isn't using Groq at all, the judge
still works as long as `GROQ_API_KEY` is set; only the *generation* step
uses your chat.py's own provider.

## What to actually do with the results

1. Run Part A first. If accuracy is weak at top_k=3 but strong at top_k=8,
   that's a real, defensible reason to bump `TOP_K` in `config.py` —
   write that down.
2. Compare fine vs coarse granularity. If coarse doesn't hurt accuracy
   much, that's worth knowing (fewer, bigger chunks = less retrieval
   noise but coarser citations) — also worth writing down either way.
3. Run Part B on whatever top_k/granularity Part A pointed you toward.
   Low groundedness with high correctness usually means the model is
   answering right but citing loosely — worth a system-prompt tweak in
   `chat.py`, not a retrieval fix.
4. Keep the numbers. "I measured retrieval accuracy across 3 top-k values
   and 2 chunking strategies, landed on X because Y" is the actual
   interview story this phase exists to produce.
