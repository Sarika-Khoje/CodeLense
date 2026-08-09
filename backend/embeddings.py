"""
Embedding generation + ChromaDB vector storage.

Design choices worth remembering for the interview:
- One Chroma *collection* per project_id. This keeps projects fully
  isolated from each other (no cross-project leakage in retrieval) and
  means deleting a project is just deleting its collection.
- fastembed (ONNX-based) instead of an API embedding model: free, runs
  locally with no network dependency at query time, and no per-token cost
  while iterating/testing. It's also lighter than sentence-transformers
  (no torch), which mattered for keeping this deployable on a small box.
- The embedding model is loaded once as a module-level singleton, not
  per-request — model load is the expensive part, embedding a batch of
  text is cheap once it's warm.
"""
from typing import List

import chromadb
from fastembed import TextEmbedding

from chunker import CodeChunk
from config import EMBEDDING_MODEL_NAME, TOP_K, VECTOR_DB_DIR

_embedding_model: TextEmbedding | None = None
_chroma_client: chromadb.ClientAPI | None = None


def get_embedding_model() -> TextEmbedding:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = TextEmbedding(model_name=EMBEDDING_MODEL_NAME)
    return _embedding_model


def get_chroma_client() -> chromadb.ClientAPI:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=str(VECTOR_DB_DIR))
    return _chroma_client


def _collection_name(project_id: str) -> str:
    # Chroma collection names must be 3-63 chars, alnum/underscore/hyphen.
    # A uuid4 project_id already satisfies this; prefix for readability.
    return f"proj_{project_id}"


def embed_texts(texts: List[str]) -> List[List[float]]:
    """Batch-embed a list of strings. Returns one vector per input string."""
    model = get_embedding_model()
    return [vec.tolist() for vec in model.embed(texts)]


def index_chunks(project_id: str, chunks: List[CodeChunk]) -> int:
    """Embed every chunk and upsert into this project's Chroma collection.
    Returns the number of chunks indexed."""
    if not chunks:
        return 0

    client = get_chroma_client()
    # Delete any pre-existing collection for this id (re-upload = re-index).
    try:
        client.delete_collection(_collection_name(project_id))
    except Exception:
        pass
    collection = client.create_collection(_collection_name(project_id))

    texts = [c.code for c in chunks]
    vectors = embed_texts(texts)

    collection.add(
        ids=[c.chunk_id for c in chunks],
        embeddings=vectors,
        documents=texts,
        metadatas=[
            {
                "file_path": c.file_path,
                "language": c.language,
                "start_line": c.start_line,
                "end_line": c.end_line,
                "function_name": c.function_name or "",
                "class_name": c.class_name or "",
            }
            for c in chunks
        ],
    )
    return len(chunks)


def retrieve(project_id: str, question: str, top_k: int = TOP_K) -> List[dict]:
    """Embed the question and return the top_k most relevant chunks with
    their metadata, ready to hand to the LLM as grounding context."""
    client = get_chroma_client()
    try:
        collection = client.get_collection(_collection_name(project_id))
    except Exception:
        return []

    query_vector = embed_texts([question])[0]
    results = collection.query(query_embeddings=[query_vector], n_results=top_k)

    if not results["ids"] or not results["ids"][0]:
        return []

    retrieved = []
    for i in range(len(results["ids"][0])):
        retrieved.append({
            "code": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": results["distances"][0][i] if results.get("distances") else None,
        })
    return retrieved


def project_has_index(project_id: str) -> bool:
    client = get_chroma_client()
    try:
        client.get_collection(_collection_name(project_id))
        return True
    except Exception:
        return False
