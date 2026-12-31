from pathlib import Path
from typing import Any

import chromadb

CHROMA_DIR = Path(__file__).resolve().parents[1] / "data" / "chroma"
COLLECTION_NAME = "scientific_publications"


def get_chroma_client() -> chromadb.PersistentClient:
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


def get_collection():
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={
            "description": "Chunks from scientific PDF publications",
            "hnsw:space": "cosine",
        },
    )


def delete_document_chunks(filename: str) -> int:
    collection = get_collection()
    existing = collection.get(where={"filename": filename}, include=[])
    ids = existing.get("ids", [])
    if ids:
        collection.delete(ids=ids)
    return len(ids)


def snapshot_document_chunks(filename: str) -> dict[str, Any]:
    return get_collection().get(
        where={"filename": filename}, include=["documents", "metadatas", "embeddings"]
    )


def restore_document_chunks(snapshot: dict[str, Any]) -> None:
    if snapshot.get("ids"):
        get_collection().upsert(
            ids=snapshot["ids"], documents=snapshot["documents"],
            metadatas=snapshot["metadatas"], embeddings=snapshot["embeddings"],
        )


def index_chunks(
    filename: str,
    chunks_with_embeddings: list[dict[str, Any]],
) -> dict[str, Any]:
    collection = get_collection()

    ids: list[str] = []
    documents: list[str] = []
    embeddings: list[list[float]] = []
    metadatas: list[dict[str, Any]] = []

    for chunk in chunks_with_embeddings:
        ids.append(f"{filename}_{chunk['chunk_id']}")
        documents.append(chunk["text"])
        embeddings.append(chunk["embedding"])
        metadatas.append(
            {
                "filename": filename,
                "chunk_id": chunk["chunk_id"],
                "page_number": int(chunk["page_number"]),
                "start_char": int(chunk["start_char"]),
                "end_char": int(chunk["end_char"]),
            }
        )

    previous = snapshot_document_chunks(filename)
    try:
        delete_document_chunks(filename)
        if ids:
            collection.upsert(ids=ids, documents=documents, embeddings=embeddings, metadatas=metadatas)
    except Exception:
        delete_document_chunks(filename)
        restore_document_chunks(previous)
        raise

    return {
        "collection": COLLECTION_NAME,
        "indexed_chunks": len(ids),
        "filename": filename,
    }


def search_similar_chunks(
    query_embedding: list[float],
    top_k: int = 5,
    filename: str | None = None,
) -> list[dict[str, Any]]:
    collection = get_collection()
    count = collection.count()
    if count == 0:
        return []

    query_params: dict[str, Any] = {
        "query_embeddings": [query_embedding],
        "n_results": min(max(1, top_k), count),
        "include": ["documents", "metadatas", "distances"],
    }
    if filename:
        query_params["where"] = {"filename": filename}

    try:
        results = collection.query(**query_params)
    except Exception:
        # A filename filter may match no records. Treat that as no results.
        if filename:
            return []
        raise

    ids = (results.get("ids") or [[]])[0]
    documents = (results.get("documents") or [[]])[0]
    metadatas = (results.get("metadatas") or [[]])[0]
    distances = (results.get("distances") or [[]])[0]

    return [
        {
            "id": item_id,
            "text": document,
            "metadata": metadata,
            "distance": distance,
        }
        for item_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances
        )
    ]


def get_collection_count() -> int:
    return get_collection().count()
