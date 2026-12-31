from contextlib import contextmanager
from io import BytesIO
from uuid import uuid4

import chromadb
import pytest
from fastapi import HTTPException, UploadFile

from app import main
from app.services import vector_store


@pytest.fixture
def isolated_stores(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PDF_DIR", tmp_path)
    collection = chromadb.EphemeralClient().create_collection(f"test_{uuid4().hex}")
    monkeypatch.setattr(vector_store, "get_collection", lambda: collection)
    catalog = {}

    @contextmanager
    def transaction():
        old = catalog.copy()
        try:
            yield catalog
        except Exception:
            catalog.clear()
            catalog.update(old)
            raise

    def store(conn, name, size, source, arxiv_id):
        conn[name] = (size, source, arxiv_id)

    def remove(conn, name):
        conn.pop(name, None)

    monkeypatch.setattr(main.document_catalog, "transaction", transaction)
    monkeypatch.setattr(main.document_catalog, "store_in_transaction", store)
    monkeypatch.setattr(main.document_catalog, "remove_in_transaction", remove)
    return tmp_path, collection, catalog


def add_chunk(name):
    vector_store.index_chunks(name, [{"chunk_id": "chunk_1", "text": "original", "page_number": 1,
                                      "start_char": 0, "end_char": 8, "embedding": [1.0, 0.0]}])


def test_upload_and_arxiv_reject_duplicate_without_changing_original(isolated_stores, monkeypatch):
    directory, collection, catalog = isolated_stores
    name = "arxiv-2005.11401.pdf"
    main.upload_document(UploadFile(filename=name, file=BytesIO(b"original pdf")))
    add_chunk(name)
    before = catalog.copy()
    with pytest.raises(HTTPException) as upload_error:
        main.upload_document(UploadFile(filename=name, file=BytesIO(b"new pdf")))
    assert upload_error.value.status_code == 409

    def download(identifier, directory):
        (directory / name).write_bytes(b"new arxiv pdf")
        return {"filename": name, "size_bytes": 13, "arxiv_id": identifier}
    monkeypatch.setattr(main, "download_arxiv_pdf", download)
    with pytest.raises(HTTPException) as import_error:
        main.import_arxiv_document(main.ArxivRequest(identifier="2005.11401"))
    assert import_error.value.status_code == 409
    assert (directory / name).read_bytes() == b"original pdf"
    assert catalog == before
    assert collection.count() == 1


def test_failed_catalog_write_removes_new_file_and_rolls_back(isolated_stores, monkeypatch):
    directory, collection, catalog = isolated_stores
    def fail(conn, name, size, source, arxiv_id):
        conn[name] = (size, source, arxiv_id)
        raise RuntimeError("catalog failed")
    monkeypatch.setattr(main.document_catalog, "store_in_transaction", fail)
    with pytest.raises(RuntimeError):
        main.upload_document(UploadFile(filename="new.pdf", file=BytesIO(b"pdf")))
    assert not (directory / "new.pdf").exists()
    assert not catalog
    assert collection.count() == 0


def test_failed_delete_restores_file_catalog_and_vectors(isolated_stores, monkeypatch):
    directory, collection, catalog = isolated_stores
    name = "paper.pdf"
    main.upload_document(UploadFile(filename=name, file=BytesIO(b"original")))
    add_chunk(name)
    old_catalog = catalog.copy()
    original_delete = main.delete_document_chunks
    def fail_after_delete(filename):
        original_delete(filename)
        raise RuntimeError("vector deletion failed")
    monkeypatch.setattr(main, "delete_document_chunks", fail_after_delete)
    with pytest.raises(RuntimeError):
        main.delete_document(name)
    assert (directory / name).read_bytes() == b"original"
    assert catalog == old_catalog
    assert collection.get(where={"filename": name})["documents"] == ["original"]


def test_failed_catalog_commit_restores_deleted_file_and_vectors(isolated_stores, monkeypatch):
    directory, collection, catalog = isolated_stores
    name = "paper.pdf"
    main.upload_document(UploadFile(filename=name, file=BytesIO(b"original")))
    add_chunk(name)
    old_catalog = catalog.copy()

    @contextmanager
    def failing_commit():
        old = catalog.copy()
        try:
            yield catalog
            raise RuntimeError("commit failed")
        except Exception:
            catalog.clear()
            catalog.update(old)
            raise

    monkeypatch.setattr(main.document_catalog, "transaction", failing_commit)
    with pytest.raises(RuntimeError):
        main.delete_document(name)
    assert (directory / name).read_bytes() == b"original"
    assert catalog == old_catalog
    assert collection.get(where={"filename": name})["documents"] == ["original"]


def test_successful_delete_removes_all_stores(isolated_stores):
    directory, collection, catalog = isolated_stores
    name = "paper.pdf"
    main.upload_document(UploadFile(filename=name, file=BytesIO(b"original")))
    add_chunk(name)
    assert main.delete_document(name)["removed_chunks"] == 1
    assert not (directory / name).exists()
    assert not catalog
    assert collection.count() == 0


def test_failed_reindex_restores_previous_vectors(isolated_stores, monkeypatch):
    _, collection, _ = isolated_stores
    add_chunk("paper.pdf")
    class FailOnceCollection:
        failed = False
        def __getattr__(self, name):
            return getattr(collection, name)
        def upsert(self, **kwargs):
            if not self.failed:
                self.failed = True
                raise RuntimeError("upsert failed")
            return collection.upsert(**kwargs)
    failing = FailOnceCollection()
    monkeypatch.setattr(vector_store, "get_collection", lambda: failing)
    with pytest.raises(RuntimeError):
        add_chunk("paper.pdf")
    assert collection.get(where={"filename": "paper.pdf"})["documents"] == ["original"]
