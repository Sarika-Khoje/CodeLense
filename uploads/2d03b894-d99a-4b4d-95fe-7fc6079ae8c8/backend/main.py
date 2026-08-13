"""
FastAPI app for CodeLense — an AI codebase assistant.

Routes:
  POST /upload                    -> upload a ZIP, extract + chunk + embed + index it
  POST /upload-from-github         -> import a public GitHub repo the same way
  POST /chat                       -> ask a question about an indexed project
  GET  /projects/{id}               -> basic status check for a project
  GET  /projects/{id}/files          -> list a project's indexed source files
  GET  /projects/{id}/file            -> read one file's raw content
  POST /explain                        -> AI explanation + metadata for one file
  GET  /projects/{id}/functions          -> list functions/methods/classes in one file
  POST /generate-test                     -> generate a unit test for one function/method
  POST /analyze                         -> bug/security issue scan for one file
  POST /generate-readme                 -> generate a README.md draft for the whole project
  POST /architecture                     -> high-level architecture explanation for the project
  GET  /projects/{id}/endpoints          -> extract + describe every API route found in the code

Run with: uvicorn main:app --reload --port 8000
Then open http://localhost:8000/docs for the interactive Swagger UI —
no frontend needed to test the backend directly.
"""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from chat import answer_question
from chunker import chunk_file, chunk_project
from config import SUPPORTED_LANGUAGES, UPLOAD_DIR
from embeddings import index_chunks, project_has_index
from analyze import find_issues
from architecture import generate_architecture_explanation
from testgen import find_function_chunk, generate_unit_test
from endpoints import get_endpoints
from explain import explain_file
from github_import import download_repo_zip
from readme_gen import generate_readme
from upload import list_source_files, save_and_extract, save_and_extract_upload

app = FastAPI(
    title="CodeLense API",
    description="Upload a codebase, ask grounded questions about it, get cited answers.",
    version="0.1.0",
)

# Wide open for local dev / Phase 2 frontend on a different port.
# Tighten this before deploying anywhere public.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _internal_error_response(exc: Exception) -> JSONResponse:
    """Build a 500 response for an unexpected error.

    Deliberately NOT done via @app.exception_handler(Exception): Starlette
    special-cases handlers registered for the bare Exception class and
    moves them into ServerErrorMiddleware, which sits *outside*
    CORSMiddleware in the stack -- so a response built that way never gets
    CORS headers attached, and the browser blocks it, surfacing as a bare
    "Failed to fetch" with no real error message. Returning a JSONResponse
    directly from inside a route (see try/except blocks below) is a normal
    return value, so it flows back out through CORSMiddleware like any
    other response and the real error reaches the frontend."""
    return JSONResponse(status_code=500, content={"detail": f"{type(exc).__name__}: {exc}"})


class ChatRequest(BaseModel):
    project_id: str
    question: str


class ChatResponse(BaseModel):
    answer: str
    sources: list


class UploadResponse(BaseModel):
    project_id: str
    files_found: int
    chunks_indexed: int


class GithubImportRequest(BaseModel):
    repo_url: str


class FileInfo(BaseModel):
    path: str
    language: str


class FileContentResponse(BaseModel):
    path: str
    language: str
    content: str
    line_count: int


class FunctionInfo(BaseModel):
    name: str
    kind: str  # "function" | "method" | "class"
    start_line: int
    end_line: int


class TestGenRequest(BaseModel):
    project_id: str
    file_path: str
    start_line: int
    end_line: int


class TestGenResponse(BaseModel):
    function_name: str
    language: str
    test_code: str


class ExplainRequest(BaseModel):
    project_id: str
    file_path: str


class ExplainResponse(BaseModel):
    file_path: str
    language: str
    line_count: int
    chunk_count: int
    explanation: str


class Issue(BaseModel):
    severity: str
    title: str
    description: str
    line: Optional[int] = None


class AnalyzeRequest(BaseModel):
    project_id: str
    file_path: str


class AnalyzeResponse(BaseModel):
    file_path: str
    issues: List[Issue]


class EndpointInfo(BaseModel):
    method: str
    path: str
    file_path: str
    line: int
    handler: Optional[str] = None
    description: Optional[str] = None


class EndpointsResponse(BaseModel):
    endpoints: List[EndpointInfo]


class ReadmeRequest(BaseModel):
    project_id: str


class ReadmeResponse(BaseModel):
    readme_markdown: str


class ArchitectureRequest(BaseModel):
    project_id: str


class ArchitectureResponse(BaseModel):
    explanation: str


def _safe_project_file_path(project_id: str, rel_path: str) -> Path:
    """Resolve a user-supplied relative path against a project's upload
    directory, rejecting anything that would escape it (same 'zip slip'
    style check used in upload.py, applied here to a query-string path
    instead of a zip member)."""
    project_dir = UPLOAD_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found. Upload it first.")

    target = project_dir / rel_path
    try:
        target.resolve().relative_to(project_dir.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid file path.")

    if not target.is_file():
        raise HTTPException(status_code=404, detail="File not found in this project.")
    return target


def _chunk_and_index(project_id: str, source_label: str) -> UploadResponse:
    """Shared by /upload and /upload-from-github: chunk + embed + index an
    already-extracted project directory. Kept as one function so both
    ingestion paths can never quietly drift apart on how a project gets
    indexed once the files are on disk."""
    files = list_source_files(project_id)
    project_dir = UPLOAD_DIR / project_id
    chunks = chunk_project(files, project_dir)

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail=f"No supported source files (.py/.js/.jsx/.ts/.tsx) found in this {source_label}.",
        )

    indexed = index_chunks(project_id, chunks)
    return UploadResponse(project_id=project_id, files_found=len(files), chunks_indexed=indexed)


@app.post("/upload", response_model=UploadResponse)
async def upload_project(file: UploadFile = File(...)):
    """Accept a ZIP, extract it, AST-chunk every supported source file,
    embed the chunks, and index them in a per-project Chroma collection."""
    try:
        project_id = await save_and_extract_upload(file)
        return _chunk_and_index(project_id, source_label="ZIP")
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/upload-from-github", response_model=UploadResponse)
async def upload_from_github(request: GithubImportRequest):
    """Alternative to /upload: download a public GitHub repo's zipball and
    run it through the exact same extraction + indexing path as a manual
    ZIP upload -- see github_import.py and upload.save_and_extract."""
    try:
        zip_bytes = download_repo_zip(request.repo_url)
        project_id = save_and_extract(zip_bytes)
        return _chunk_and_index(project_id, source_label="repository")
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Answer a question about a previously uploaded project, grounded in
    retrieved code chunks, with file+line citations."""
    try:
        if not project_has_index(request.project_id):
            raise HTTPException(
                status_code=404,
                detail="No indexed project found for this project_id. Upload it first.",
            )
        if not request.question.strip():
            raise HTTPException(status_code=400, detail="Question must not be empty.")

        result = answer_question(request.project_id, request.question)
        return ChatResponse(**result)
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.get("/projects/{project_id}/files", response_model=List[FileInfo])
async def list_files(project_id: str):
    """List every indexed source file in a project, for the sidebar file tree."""
    try:
        files = list_source_files(project_id)  # raises 404 if project missing
        project_dir = UPLOAD_DIR / project_id
        result = [
            FileInfo(
                path=str(f.relative_to(project_dir)),
                language=SUPPORTED_LANGUAGES.get(f.suffix.lower(), "text"),
            )
            for f in files
        ]
        result.sort(key=lambda info: info.path)
        return result
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.get("/projects/{project_id}/file", response_model=FileContentResponse)
async def get_file(project_id: str, path: str):
    """Read one file's raw content, for the right-panel code viewer."""
    try:
        target = _safe_project_file_path(project_id, path)
        content = target.read_text(encoding="utf-8", errors="replace")
        return FileContentResponse(
            path=path,
            language=SUPPORTED_LANGUAGES.get(target.suffix.lower(), "text"),
            content=content,
            line_count=content.count("\n") + 1,
        )
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/explain", response_model=ExplainResponse)
async def explain(request: ExplainRequest):
    """AI explanation + basic metadata for one file, for the right panel."""
    try:
        target = _safe_project_file_path(request.project_id, request.file_path)
        content = target.read_text(encoding="utf-8", errors="replace")
        language = SUPPORTED_LANGUAGES.get(target.suffix.lower(), "text")
        project_dir = UPLOAD_DIR / request.project_id

        chunk_count = len(chunk_file(target, project_dir))
        explanation = explain_file(request.file_path, language, content)

        return ExplainResponse(
            file_path=request.file_path,
            language=language,
            line_count=content.count("\n") + 1,
            chunk_count=chunk_count,
            explanation=explanation,
        )
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.get("/projects/{project_id}/functions", response_model=List[FunctionInfo])
async def list_functions(project_id: str, file_path: str):
    """List every function/method/class in one file (via the same
    tree-sitter chunking used everywhere else), so the frontend can offer
    a picker for 'generate a unit test for which function'."""
    try:
        target = _safe_project_file_path(project_id, file_path)
        project_dir = UPLOAD_DIR / project_id
        chunks = chunk_file(target, project_dir)

        result = []
        for c in chunks:
            if c.function_name:
                name = c.function_name
                kind = "method" if c.class_name else "function"
            elif c.class_name:
                name = c.class_name
                kind = "class"
            else:
                continue
            result.append(
                FunctionInfo(name=name, kind=kind, start_line=c.start_line, end_line=c.end_line)
            )
        return result
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/generate-test", response_model=TestGenResponse)
async def generate_test_route(request: TestGenRequest):
    """Generate a unit test for exactly one function/method, identified by
    file + line range -- see testgen.py for why it's scoped this narrowly."""
    try:
        chunk = find_function_chunk(
            request.project_id, request.file_path, request.start_line, request.end_line
        )
        if chunk is None:
            raise HTTPException(
                status_code=404,
                detail=(
                    "No function found at that location. The file may have changed "
                    "since its function list was loaded -- try reopening the file."
                ),
            )
        test_code = generate_unit_test(chunk)
        return TestGenResponse(
            function_name=chunk.function_name or chunk.class_name or "code",
            language=chunk.language,
            test_code=test_code,
        )
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest):
    """Bug/security scan for one file. Same whole-file-no-retrieval shape
    as /explain -- see analyze.py for why, plus the JSON-parsing fallback
    that keeps a malformed model response from failing the whole request."""
    try:
        target = _safe_project_file_path(request.project_id, request.file_path)
        content = target.read_text(encoding="utf-8", errors="replace")
        language = SUPPORTED_LANGUAGES.get(target.suffix.lower(), "text")

        issues = find_issues(request.file_path, language, content)
        return AnalyzeResponse(file_path=request.file_path, issues=issues)
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/generate-readme", response_model=ReadmeResponse)
async def generate_readme_route(request: ReadmeRequest):
    """Generate a README.md draft from a structural outline of the whole
    project (every file's function/class signatures), not full source and
    not retrieval -- see readme_gen.py for why."""
    try:
        if not project_has_index(request.project_id):
            raise HTTPException(
                status_code=404,
                detail="No indexed project found for this project_id. Upload it first.",
            )
        markdown = generate_readme(request.project_id)
        return ReadmeResponse(readme_markdown=markdown)
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.post("/architecture", response_model=ArchitectureResponse)
async def architecture_route(request: ArchitectureRequest):
    """High-level architecture explanation, grounded in a real detected
    import/dependency map (not guessed from file names) -- see
    architecture.py for how the import map is built."""
    try:
        if not project_has_index(request.project_id):
            raise HTTPException(
                status_code=404,
                detail="No indexed project found for this project_id. Upload it first.",
            )
        explanation = generate_architecture_explanation(request.project_id)
        return ArchitectureResponse(explanation=explanation)
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.get("/projects/{project_id}/endpoints", response_model=EndpointsResponse)
async def list_endpoints(project_id: str):
    """API endpoint extraction: regex-found routes (deterministic, zero
    hallucination risk on *whether* an endpoint exists) plus a single
    batched LLM call for one-line descriptions -- see endpoints.py."""
    try:
        found = get_endpoints(project_id)  # raises 404 if project missing
        return EndpointsResponse(endpoints=[EndpointInfo(**e) for e in found])
    except HTTPException:
        raise
    except Exception as exc:
        return _internal_error_response(exc)


@app.get("/projects/{project_id}")
async def project_status(project_id: str):
    return {
        "project_id": project_id,
        "indexed": project_has_index(project_id),
    }


@app.get("/")
async def root():
    return {"status": "ok", "service": "CodeLense API — see /docs"}
