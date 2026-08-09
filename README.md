# CodeLense — AI Codebase Assistant

Upload a zipped codebase, ask questions about it in plain English, get
answers grounded in the actual code — with file + line citations for every
claim. Full dashboard: sidebar with project files and chat history, a chat
panel, and a file panel with syntax-highlighted code + AI explanations.

**100% free to run.** No paid API keys anywhere:
- Embeddings: `fastembed` (local ONNX model, runs on CPU, no network call
  at query time once the model is cached)
- LLM: Groq's free tier (fast inference on open models like Llama)
- Vector DB: ChromaDB (embedded, no separate server/hosting)

---

## Setup

**Backend:**
```bash
cd ai-codebase-assistant
pip install -r requirements.txt

cp .env.example .env
# edit .env and paste in a free Groq key from https://console.groq.com/keys

cd backend
uvicorn main:app --reload --port 8000
```

**Frontend** (in another terminal):
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** for the full dashboard, or
**http://localhost:8000/docs** to hit the backend directly via Swagger UI.

The first `/upload` call will take a little longer than normal — fastembed
downloads its ~130MB ONNX model the first time it's used and caches it
locally after that.

### Sanity-checking without a Groq key or internet
`backend/_smoke_test.py` runs the whole pipeline (chunk → embed → index →
retrieve → prompt-build) with the embedding model and the LLM call both
mocked out, so you can verify the wiring is correct before you even have a
key:
```bash
cd backend && python _smoke_test.py
```

---

## Project structure

```
ai-codebase-assistant/
  backend/
    main.py          # FastAPI app, all routes
    upload.py         # ZIP upload, safe extraction, ignored-dir filtering
    chunker.py         # tree-sitter AST-based chunking (functions/classes)
    embeddings.py       # fastembed embedding generation + Chroma storage
    chat.py              # retrieval-grounded Q&A via Groq
    explain.py             # whole-file AI explanation (no retrieval) via Groq
    config.py               # env var loading, constants
    _smoke_test.py            # offline pipeline check (no network/API key needed)
  frontend/
    src/
      App.tsx                  # layout composition + top-level state
      components/
        Sidebar.tsx              # upload, file list, chat history, settings
        ChatPanel.tsx              # message thread + input
        FilePanel.tsx                # selected file: code view + AI explain
        MarkdownMessage.tsx            # renders answers, syntax-highlighted code blocks
      hooks/useDarkMode.ts               # dark mode toggle, persisted
      api.ts, types.ts                     # typed backend client
  eval/                # Phase 3 evaluation scripts — see eval/README.md
  uploads/            # extracted projects (gitignored)
  vector_db/           # Chroma persistence (gitignored)
  requirements.txt
  .env.example
```

### Backend routes
| Route | Purpose |
|---|---|
| `POST /upload` | upload a ZIP, extract + chunk + embed + index it |
| `POST /upload-from-github` | import a public GitHub repo the same way |
| `POST /chat` | ask a question, grounded in retrieved chunks + citations |
| `GET /projects/{id}` | check whether a project is indexed |
| `GET /projects/{id}/files` | list a project's indexed source files |
| `GET /projects/{id}/file?path=...` | read one file's raw content |
| `POST /explain` | AI explanation + metadata for one file |
| `GET /projects/{id}/functions` | list functions/methods/classes in one file |
| `POST /generate-test` | generate a unit test for one function/method |
| `POST /analyze` | bug/security issue scan for one file |
| `POST /generate-readme` | generate a README.md draft for the whole project |
| `GET /projects/{id}/endpoints` | extract + describe every API route found in the code |
| `POST /architecture` | high-level architecture explanation for the project |

---

## Design decisions (for interview prep)

**Why AST-based chunking instead of fixed-size chunks?**
Splitting code every N characters routinely cuts a function in half — the
retriever then returns an incomplete unit, or you patch it with overlap
windows that still don't guarantee a whole logical block. Parsing each file
into an AST with `tree-sitter` and chunking on function/class/method
boundaries means every chunk is something a developer would recognize as
"one unit of code." It's also what makes citations meaningful: "see
`auth.py:14-30`" only means something if those lines are a coherent
function, not an arbitrary character window.

**Why tree-sitter specifically?**
It's a single parsing library with grammars for dozens of languages, so
adding a new supported language later (Go, Rust, etc.) is a `config.py`
entry plus a grammar, not a new parser integration. It's also fast — it's
built for editors to re-parse on every keystroke, so parsing a whole
project at upload time is cheap.

**Why fastembed instead of sentence-transformers or a paid embedding API?**
Three real constraints drove this: no paid API keys, no GPU, and a
reasonably light install. `fastembed` runs the embedding model via ONNX
Runtime — no `torch` dependency (a 1-2GB+ install with real CPU overhead
even for small batches), and no per-request API cost or network dependency
once the model is cached. The trade-off is embedding quality is a notch
below a large hosted model — worth naming explicitly in an interview, along
with why it's an acceptable trade-off at this scale (a single project is
usually a few hundred to a few thousand chunks, not millions, so the
retrieval-quality gap is unlikely to be the bottleneck).

**Why Groq for the LLM?**
Free tier, and it's noticeably fast (LPU-based inference), which matters
for a chat UI where perceived latency is part of the experience. Swapping
providers later is a one-file change (`chat.py`/`explain.py`) since the
rest of the pipeline (retrieval, prompt construction) doesn't know or care
which LLM is on the other end of `_get_client()`.

**Why one Chroma collection per project?**
Full isolation — a question about Project A can never accidentally surface
a chunk from Project B. It also makes "delete a project" trivial (delete
one collection) instead of needing a `project_id` filter on every query,
which is both simpler and safer (no risk of a missing filter leaking data
across projects).

**Why is grounding structural, not just a prompt instruction?**
The system prompt tells the LLM to answer only from the retrieved chunks —
but the more important guarantee is that retrieved chunks are *the only
code the model ever sees*. We don't send it the whole file or project; we
send exactly the top-K chunks Chroma returned. So if those chunks don't
contain the answer, saying "I don't see that in the retrieved code" isn't
just following instructions — it's the only truthful thing the model *can*
say, since it has no other code to draw on. `explain.py` deliberately
breaks this pattern on purpose (see below) — worth being able to explain
*why* a RAG app would ever bypass its own retrieval step.

**Why does `/explain` skip retrieval and send the whole file instead?**
`chat.py` and `explain.py` solve different problems. Chat questions are
open-ended ("how does auth work?") and could touch any part of the
codebase, so retrieval picks the most relevant chunks. `/explain` always
has exactly one target: the specific file the user clicked. Retrieval would
add risk with no benefit there — it might rank parts of that same file as
"less relevant" and omit them from context, producing a summary based on a
partial view of a file the user is looking at in full on screen. Sending
the whole file directly is both simpler and more accurate for that
specific, narrow task — a reminder that "always retrieve" isn't a RAG law,
it's a tool that fits some sub-problems and not others.

**Known limitations (intentional, deferred to later phases):**
- Retrieval is unweighted top-K similarity search — no re-ranking, no
  hybrid keyword+vector search yet (measured in Phase 3, see `eval/`).
- No incremental re-indexing — re-uploading a project fully re-chunks and
  re-embeds it rather than diffing changed files.
- Chat history lives only in the browser tab's React state — refreshing
  the page clears it. No backend persistence yet.
- Class-level chunks and their methods are indexed as separate,
  independently-retrievable chunks — this favors precision over broader
  context; Phase 5's "architecture explanation" feature will need a
  different, broader retrieval strategy instead of top-K similarity.

---

## Phase 3 — Evaluation

See `eval/README.md`. Measures retrieval accuracy across top-k and chunk
granularity variants (no LLM needed), plus LLM-as-judge answer quality
scoring against a 20-question reference set — using CodeLense's own
backend as the target codebase.

## Phase 4 — Dashboard UI

Full layout: a left sidebar (upload, project file tree, chat history,
dark-mode toggle), a center chat panel (markdown-rendered answers with
syntax-highlighted, copyable code blocks, and citation strips), and a
right file panel (syntax-highlighted source, file metadata, an on-demand
AI explanation via `/explain`). Responsive: sidebar and file panel collapse
into slide-over overlays below the `md`/`lg` breakpoints, with a hamburger
toggle in the chat panel's mobile header.

## Phase 5 — Extra AI features (complete)

Added one at a time, each independently testable:

- [x] **README generation** — "Generate README" in the sidebar's AI Tools
  section calls `/generate-readme` (`backend/readme_gen.py`), which builds
  a structural outline (every file + its function/class signatures, no
  full source) from the same tree-sitter chunking Phase 1 already does,
  and sends *that* to the LLM instead of raw retrieval — see the "Why does
  `/explain` skip retrieval" section above for the same reasoning applied
  project-wide. Result renders in a right-panel `ReadmePanel` with copy and
  download-as-`README.md` buttons.
- [x] **Bug / security issue detection** — "Scan for issues" next to "Explain
  this file" in the file panel, calls `/analyze` (`backend/analyze.py`).
  Same whole-file-no-retrieval shape as `/explain`, but the output has to
  be *structured* (severity/title/line) instead of prose so the UI can
  render a real issue list — the LLM is asked to return a JSON array, and
  since nothing guarantees an LLM actually returns valid JSON even when
  told to, a malformed response degrades gracefully into a single
  low-severity "unstructured response" note instead of failing the whole
  request (see `analyze._parse_issues`, unit-tested against valid JSON,
  fenced JSON, and outright garbage).
- [x] **API endpoint extraction** — "Extract API endpoints" in the sidebar's
  Tools section calls `GET /projects/{id}/endpoints` (`backend/endpoints.py`).
  Unlike every other Phase 5 feature, this one is deliberately **not**
  primarily an LLM task: listing "every route in the code" is exactly the
  kind of factual claim where hallucination is worst (inventing a route
  that doesn't exist, or missing a real one), and it's also a solved
  pattern-matching problem. So regex finds the routes — FastAPI/Flask-style
  decorators and Express-style `app.get(...)` calls — which is exhaustive
  within its patterns and structurally cannot invent a match that isn't
  literally in the source. The LLM is only used afterward, in a *single
  batched call* covering every endpoint at once, to write a one-line
  description per route from its handler name/signature — a much smaller,
  lower-stakes task than "find every route," with the same malformed-JSON
  fallback pattern as `/analyze` (mismatched description count → leave
  descriptions blank rather than fail the request). Verified against
  CodeLense's own `main.py`: found all 10 real routes with correct
  method/path/line/handler, zero false positives.
- [x] **Architecture explanation** — "Explain architecture" in the sidebar's
  Tools section calls `POST /architecture` (`backend/architecture.py`).
  Reuses `readme_gen.py`'s structural outline, but adds one more grounded
  signal on top: a per-file *local import map*, extracted via regex
  (Python `from x import`/`import x`, JS/TS relative `import`/`require`),
  showing which project files actually import which other project files.
  Without this, an LLM asked to "explain the architecture" from file/function
  names alone would be guessing at how modules relate — the import map gives
  it a real, detected dependency graph to describe instead of inferring one
  from naming conventions. Verified the extractor against a fixture with a
  known `main.py -> auth.py` import (correctly detected, nothing spurious)
  and confirmed bare package imports (e.g. `react`) are correctly excluded
  since they aren't part of the project's own architecture.
- [x] **Unit test generation for a selected function** — the file panel's
  "Generate unit test" section lists every function/method/class in the
  open file (`GET /projects/{id}/functions`, plain tree-sitter chunking,
  no LLM) in a dropdown, then `POST /generate-test`
  (`backend/testgen.py`) sends *only that one function's* code to Groq.
  Deliberately scoped to a single function rather than "generate tests for
  this whole file": a narrowly-scoped prompt produces a focused, useful
  test, while asking for coverage of every function at once tends to
  produce shallow coverage of everything. The function is re-located by
  exact file+line-range match against a fresh re-chunk of the file (not a
  cached chunk_id) — if the file changed since the dropdown was populated,
  this fails closed with a clear 404 asking the user to reopen the file,
  rather than silently generating a test against stale code.

## Beyond the plan — GitHub repo import

Originally slated for a later "FUTURE" milestone, brought forward: instead
of requiring a manual ZIP, you can paste a public GitHub repo URL directly
in the sidebar ("or" divider below the upload button).

`backend/github_import.py` downloads the repo's zipball from
`codeload.github.com` and feeds it through `upload.py`'s exact same
extraction/safety logic a manual ZIP upload uses (`upload.save_and_extract`)
— one code path handles both entry points, so they can't quietly drift
apart on safety behavior. Two small engineering details worth naming:

- **Default branch detection avoids GitHub's API rate limit in the common
  case.** Instead of always calling `api.github.com` to ask for a repo's
  default branch (a real cost: unauthenticated requests are capped at
  60/hour/IP), it tries `main` and `master` directly against `codeload`
  first — covering the overwhelming majority of repos — and only falls
  back to the API call for the rare repo with a different default branch
  name (e.g. `develop`).
- **GitHub's zipball wraps everything in one folder** (e.g.
  `repo-main/backend/main.py`). `_flatten_single_root()` hoists that
  wrapper's contents up a level after extraction, so a GitHub import
  produces the same clean relative file paths a normal ZIP upload would,
  rather than every citation and file path in the app carrying a redundant
  `repo-main/` prefix.

Verified against real public repos end-to-end (download → extract →
flatten → chunk), including error handling for invalid URLs, private/
nonexistent repos, and a real rate-limit response from GitHub's API.
