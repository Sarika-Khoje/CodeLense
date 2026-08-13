"""
AST-based chunking using tree-sitter.

Why not fixed-size chunking? Splitting code every N characters routinely
cuts a function in half, so the retrieved context is either incomplete or
requires overlap hacks that still don't guarantee a full logical unit.
Parsing the file into an AST and chunking on function/class/method
boundaries means every chunk the retriever can return is something a human
would actually recognize as "a unit of code" — which is also what makes
citations (file + line range) meaningful instead of arbitrary.

Versions pinned in requirements.txt: tree-sitter==0.21.3,
tree-sitter-languages==1.10.2 (newer tree-sitter changed its Language
binding API in a way that breaks tree-sitter-languages' prebuilt grammars).
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from tree_sitter_languages import get_parser

from config import SUPPORTED_LANGUAGES

# Node types, per language, that count as a "logical unit" worth its own chunk.
CHUNK_NODE_TYPES = {
    "python": {"function_definition", "class_definition"},
    "javascript": {
        "function_declaration", "class_declaration", "method_definition",
        "arrow_function", "function_expression",
    },
    "typescript": {
        "function_declaration", "class_declaration", "method_definition",
        "arrow_function", "function_expression", "interface_declaration",
    },
    "tsx": {
        "function_declaration", "class_declaration", "method_definition",
        "arrow_function", "function_expression", "interface_declaration",
    },
}


@dataclass
class CodeChunk:
    """One retrievable unit: a function/class body plus where it came from."""
    file_path: str          # relative path, shown in citations
    language: str
    code: str
    start_line: int          # 1-indexed, inclusive
    end_line: int             # 1-indexed, inclusive
    function_name: Optional[str] = None
    class_name: Optional[str] = None
    chunk_id: str = field(default="")

    def __post_init__(self):
        if not self.chunk_id:
            self.chunk_id = f"{self.file_path}:{self.start_line}-{self.end_line}"


def _find_name(node, source: bytes) -> Optional[str]:
    """Look for an 'identifier'/'property_identifier' child = the def's name."""
    for child in node.children:
        if child.type in ("identifier", "property_identifier", "type_identifier"):
            return source[child.start_byte:child.end_byte].decode("utf-8", "ignore")
    return None


def _walk(node, lang: str, source: bytes, rel_path: str, class_name: Optional[str],
           chunks: List[CodeChunk], split_methods: bool = True):
    node_types = CHUNK_NODE_TYPES[lang]

    if node.type in node_types:
        name = _find_name(node, source)
        code = source[node.start_byte:node.end_byte].decode("utf-8", "ignore")
        is_class = "class" in node.type
        chunks.append(CodeChunk(
            file_path=rel_path,
            language=lang,
            code=code,
            start_line=node.start_point[0] + 1,
            end_line=node.end_point[0] + 1,
            function_name=None if is_class else name,
            class_name=name if is_class else class_name,
        ))
        # Recurse into class bodies to also capture methods as their own
        # chunks (finer-grained retrieval), but don't recurse into function
        # bodies -- nested closures would just add noise. split_methods=False
        # keeps the class as a single chunk instead (coarser granularity) --
        # used by eval/ to compare retrieval accuracy across granularities.
        if is_class and split_methods:
            for child in node.children:
                _walk(child, lang, source, rel_path, name, chunks, split_methods)
        return

    for child in node.children:
        _walk(child, lang, source, rel_path, class_name, chunks, split_methods)


def chunk_file(file_path: Path, project_root: Path, split_methods: bool = True) -> List[CodeChunk]:
    """Parse one source file into a list of CodeChunks. Falls back to a
    whole-file chunk if no function/class nodes are found (e.g. a config
    or script file with only top-level statements) so nothing is silently
    dropped from the index."""
    ext = file_path.suffix.lower()
    lang = SUPPORTED_LANGUAGES.get(ext)
    if lang is None:
        return []

    try:
        source = file_path.read_bytes()
    except OSError:
        return []

    if not source.strip():
        return []

    rel_path = str(file_path.relative_to(project_root))
    parser = get_parser(lang)
    tree = parser.parse(source)

    chunks: List[CodeChunk] = []
    _walk(tree.root_node, lang, source, rel_path, None, chunks, split_methods)

    if not chunks:
        text = source.decode("utf-8", "ignore")
        line_count = text.count("\n") + 1
        chunks.append(CodeChunk(
            file_path=rel_path,
            language=lang,
            code=text,
            start_line=1,
            end_line=line_count,
        ))

    return chunks


def chunk_project(file_paths: List[Path], project_root: Path, split_methods: bool = True) -> List[CodeChunk]:
    all_chunks: List[CodeChunk] = []
    for fp in file_paths:
        all_chunks.extend(chunk_file(fp, project_root, split_methods))
    return all_chunks
