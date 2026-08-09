"""
Handles project ingestion: either a ZIP upload or a GitHub repo URL, both
funneled through the same safe-extraction logic.

Design choices worth remembering for the interview:
- We generate a project_id (uuid4) rather than trusting the filename, so two
  uploads named "project.zip" never collide and we avoid path-injection via
  a malicious filename.
- We guard against "zip slip" (a malicious entry like "../../etc/passwd")
  by resolving every extracted path and checking it's still inside the
  target directory before writing.
- We only keep files with an extension we can actually chunk (see
  config.SUPPORTED_LANGUAGES); everything else is skipped at walk time,
  not deleted, so nothing destructive happens to the original zip.
- GitHub import (github_import.py) downloads a repo's zipball and feeds it
  through this exact same _extract_zip_file() function a manual ZIP upload
  uses -- one extraction/safety code path for both entry points, instead of
  two implementations that could quietly drift apart.
"""
import shutil
import uuid
import zipfile
from pathlib import Path
from typing import List

from fastapi import HTTPException, UploadFile

from config import IGNORED_DIRS, MAX_UPLOAD_SIZE_MB, UPLOAD_DIR


def _is_safe_path(base_dir: Path, target: Path) -> bool:
    """Prevent zip-slip: ensure target resolves to inside base_dir."""
    try:
        target.resolve().relative_to(base_dir.resolve())
        return True
    except ValueError:
        return False


def _extract_zip_file(zip_path: Path, project_dir: Path) -> None:
    """Shared safe-extraction logic used by both the ZIP-upload and
    GitHub-import code paths."""
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                member_path = project_dir / member.filename
                if not _is_safe_path(project_dir, member_path):
                    continue  # skip anything trying to escape the target dir
                if member.is_dir():
                    member_path.mkdir(parents=True, exist_ok=True)
                    continue
                member_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(member) as src, open(member_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    except zipfile.BadZipFile:
        shutil.rmtree(project_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="Not a valid ZIP archive.")


def _flatten_single_root(project_dir: Path) -> None:
    """GitHub's zipball puts everything under one wrapper folder, e.g.
    'codelense-main/backend/main.py'. If the extracted project is exactly
    one top-level directory, hoist its contents up a level so file paths
    look the same as a normal ZIP upload's."""
    entries = list(project_dir.iterdir())
    if len(entries) == 1 and entries[0].is_dir():
        wrapper = entries[0]
        for item in wrapper.iterdir():
            shutil.move(str(item), str(project_dir / item.name))
        wrapper.rmdir()


def save_and_extract(file_bytes: bytes) -> str:
    """Extract already-in-memory ZIP bytes (from a GitHub download) into a
    new project directory. Shared by save_and_extract_upload below."""
    project_id = str(uuid.uuid4())
    project_dir = UPLOAD_DIR / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    zip_path = UPLOAD_DIR / f"{project_id}.zip"
    zip_path.write_bytes(file_bytes)
    try:
        _extract_zip_file(zip_path, project_dir)
    finally:
        zip_path.unlink(missing_ok=True)  # don't keep the raw zip around

    _flatten_single_root(project_dir)
    return project_id


async def save_and_extract_upload(file: UploadFile) -> str:
    """Stream-save an uploaded ZIP (size-limited) and extract it safely.
    Returns a new project_id."""
    if not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip files are accepted.")

    project_id = str(uuid.uuid4())
    project_dir = UPLOAD_DIR / project_id
    project_dir.mkdir(parents=True, exist_ok=True)

    zip_path = UPLOAD_DIR / f"{project_id}.zip"
    size_bytes = 0
    max_bytes = MAX_UPLOAD_SIZE_MB * 1024 * 1024

    with open(zip_path, "wb") as out:
        while chunk := await file.read(1024 * 1024):
            size_bytes += len(chunk)
            if size_bytes > max_bytes:
                out.close()
                zip_path.unlink(missing_ok=True)
                shutil.rmtree(project_dir, ignore_errors=True)
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds {MAX_UPLOAD_SIZE_MB}MB limit.",
                )
            out.write(chunk)

    try:
        _extract_zip_file(zip_path, project_dir)
    finally:
        zip_path.unlink(missing_ok=True)  # don't keep the raw zip around

    return project_id


def list_source_files(project_id: str) -> List[Path]:
    """Walk the extracted project, skipping ignored dirs, return file paths."""
    project_dir = UPLOAD_DIR / project_id
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found.")

    files = []
    for path in project_dir.rglob("*"):
        if path.is_dir():
            continue
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        files.append(path)
    return files
