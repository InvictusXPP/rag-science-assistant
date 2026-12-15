"""Optional PostgreSQL catalog; PDFs remain files and embeddings remain in Chroma."""
import os
import psycopg


def is_configured() -> bool:
    return bool(os.getenv("DATABASE_URL"))


def ensure_schema(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS documents (
        filename TEXT PRIMARY KEY, size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0),
        source TEXT NOT NULL, arxiv_id TEXT, updated_at TIMESTAMPTZ NOT NULL DEFAULT now())""")


def upsert_document(filename: str, size_bytes: int, source: str = "upload", arxiv_id: str | None = None):
    if not is_configured():
        return False
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as conn:
        ensure_schema(conn)
        conn.execute("""INSERT INTO documents (filename, size_bytes, source, arxiv_id)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (filename) DO UPDATE SET size_bytes = EXCLUDED.size_bytes,
            source = EXCLUDED.source, arxiv_id = EXCLUDED.arxiv_id, updated_at = now()""",
            (filename, size_bytes, source, arxiv_id))
    return True


def delete_document(filename: str):
    if not is_configured():
        return False
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as conn:
        ensure_schema(conn)
        conn.execute("DELETE FROM documents WHERE filename = %s", (filename,))
    return True


def list_catalog() -> dict:
    if not is_configured():
        return {}
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as conn:
        ensure_schema(conn)
        return {row[0]: {"source": row[1], "arxiv_id": row[2]} for row in
                conn.execute("SELECT filename, source, arxiv_id FROM documents")}


def sync_local_documents(documents: list[dict]):
    """Register pre-existing files without overwriting import provenance."""
    if not is_configured():
        return
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=5) as conn:
        ensure_schema(conn)
        for doc in documents:
            conn.execute("""INSERT INTO documents (filename, size_bytes, source)
                VALUES (%s, %s, 'local') ON CONFLICT (filename) DO UPDATE
                SET size_bytes = EXCLUDED.size_bytes""", (doc["filename"], doc["size_bytes"]))
