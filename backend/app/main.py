from pathlib import Path
import logging
import shutil
from tempfile import TemporaryDirectory
from threading import RLock
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services.answer_generator import prepare_sources
from app.services.arxiv_import import download_arxiv_pdf
from app.services import document_catalog
from app.services.citation_parser import analyze_citations
from app.services.chunker import create_chunks_from_pages, limit_chunks_to_model_tokens, validate_chunk_parameters
from app.services.embeddings import (
    generate_embedding,
    generate_embeddings_for_chunks,
    get_embedding_model,
    MODEL_NAME,
)
from app.services.llm_client import generate_llm_answer, generate_search_query
from app.services.pdf_extractor import extract_text_from_pdf
from app.services.prompt_builder import build_rag_prompt
from app.services.source_selection import select_sources
from app.services.vector_store import (
    COLLECTION_NAME,
    delete_document_chunks,
    get_collection_count,
    index_chunks,
    restore_document_chunks,
    search_similar_chunks,
    snapshot_document_chunks,
)

app = FastAPI(
    title="RAG Science Assistant",
    description="System do analizy publikacji naukowych z użyciem RAG",
    version="1.0.0",
)

DATA_DIR = Path(__file__).resolve().parent / "data"
PDF_DIR = DATA_DIR / "pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)
document_lock = RLock()
logger = logging.getLogger(__name__)


@app.exception_handler(RequestValidationError)
async def handle_request_validation_error(request: Request, exc: RequestValidationError):
    """Use HTTP 400 for malformed chunk parameters on chunk-related endpoints."""
    chunk_routes = {"get_document_chunks", "get_document_embeddings", "index_document", "index_all_documents"}
    route = request.scope.get("route")
    errors = exc.errors()
    if (getattr(route, "name", None) in chunk_routes and errors
            and all(tuple(error.get("loc", ())) in {("query", "chunk_size"), ("query", "overlap")}
                    for error in errors)):
        return JSONResponse(status_code=400, content={"detail": "chunk_size i overlap muszą być liczbami całkowitymi."})
    return await request_validation_exception_handler(request, exc)


def check_chunk_parameters(chunk_size: int, overlap: int) -> None:
    try:
        validate_chunk_parameters(chunk_size, overlap)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=15)
    filename: str | None = None
    search_query: str | None = None
    rewrite_query: bool = True


class ArxivRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=200)


def safe_pdf_path(filename: str) -> Path:
    clean_name = Path(filename.replace("\\", "/")).name
    if not clean_name.lower().endswith(".pdf") or clean_name != filename:
        raise HTTPException(status_code=400, detail="Nieprawidłowa nazwa pliku PDF.")
    path = PDF_DIR / clean_name
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"Nie znaleziono pliku: {clean_name}")
    return path


def read_and_chunk(
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    path = safe_pdf_path(filename)
    try:
        extracted = extract_text_from_pdf(path)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    chunks = create_chunks_from_pages(
        extracted["pages"],
        chunk_size=chunk_size,
        overlap=overlap,
    )
    model = get_embedding_model()
    chunks = limit_chunks_to_model_tokens(chunks, model.tokenizer, model.max_seq_length)
    return extracted, chunks


def index_pdf(
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict[str, Any]:
    with document_lock:
        extracted, chunks = read_and_chunk(filename, chunk_size, overlap)
        chunks_with_embeddings = generate_embeddings_for_chunks(chunks)
        indexed = index_chunks(filename, chunks_with_embeddings)
        return {
            **indexed,
            "pages_count": extracted["pages_count"],
            "embedding_model": MODEL_NAME,
            "collection_count": get_collection_count(),
        }


def store_document(stream, filename: str, source: str, arxiv_id: str | None = None) -> dict[str, Any]:
    """Store a new PDF and catalog entry, compensating for failed operations."""
    destination = PDF_DIR / filename
    installed = False
    with document_lock:
        if destination.exists():
            raise HTTPException(status_code=409, detail=f"Dokument {filename} już istnieje.")
        if snapshot_document_chunks(filename)["ids"]:
            raise HTTPException(status_code=409, detail="Indeks zawiera fragmenty dokumentu o tej nazwie; konieczne jest uporządkowanie danych.")
        try:
            with document_catalog.transaction() as conn:
                with destination.open("xb") as output:
                    installed = True
                    shutil.copyfileobj(stream, output)
                size = destination.stat().st_size
                document_catalog.store_in_transaction(conn, filename, size, source, arxiv_id)
                cataloged = conn is not None
        except FileExistsError as exc:
            if installed:
                destination.unlink(missing_ok=True)
            raise HTTPException(status_code=409, detail=f"Dokument {filename} już istnieje.") from exc
        except Exception:
            if installed:
                destination.unlink(missing_ok=True)
            raise
    return {"filename": filename, "size_bytes": size, "cataloged": cataloged}


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "RAG Science Assistant API działa"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/documents")
def list_documents() -> dict[str, Any]:
    documents = []
    for file_path in sorted(PDF_DIR.glob("*.pdf"), key=lambda item: item.name.lower()):
        documents.append(
            {
                "filename": file_path.name,
                "path": str(file_path),
                "size_bytes": file_path.stat().st_size,
            }
        )
    document_catalog.sync_local_documents(documents)
    catalog = document_catalog.list_catalog()
    for document in documents:
        document.update(catalog.get(document["filename"], {}))
    return {"documents_count": len(documents), "documents": documents}


@app.post("/documents/upload")
def upload_document(file: UploadFile = File(...)) -> dict[str, Any]:
    original_name = (file.filename or "").replace("\\", "/")
    filename = Path(original_name).name
    if not filename or not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Dozwolone są wyłącznie pliki PDF.")

    try:
        result = store_document(file.file, filename, "upload")
    finally:
        file.file.close()
    return {"message": "Dokument został przesłany.", **result}


@app.post("/documents/import-arxiv")
def import_arxiv_document(request: ArxivRequest) -> dict[str, Any]:
    import httpx
    try:
        with TemporaryDirectory(prefix=".import-", dir=PDF_DIR) as temporary_dir:
            result = download_arxiv_pdf(request.identifier, Path(temporary_dir))
            with (Path(temporary_dir) / result["filename"]).open("rb") as pdf:
                stored = store_document(pdf, result["filename"], "arxiv", result["arxiv_id"])
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Nie udało się pobrać publikacji z arXiv: {exc}") from exc
    return {**result, **stored}


@app.delete("/documents/{filename}")
def delete_document(filename: str) -> dict[str, Any]:
    with document_lock:
        path = safe_pdf_path(filename)
        snapshot = snapshot_document_chunks(filename)
        backup = PDF_DIR / f".delete-{uuid4().hex}.backup"
        moved = False
        try:
            with document_catalog.transaction() as conn:
                path.rename(backup)
                moved = True
                document_catalog.remove_in_transaction(conn, filename)
                removed_chunks = delete_document_chunks(filename)
        except Exception:
            try:
                restore_document_chunks(snapshot)
            finally:
                if moved:
                    backup.rename(path)
            raise
        try:
            backup.unlink()
        except OSError:
            logger.exception("Nie udało się usunąć kopii po usunięciu dokumentu: %s", backup.name)
    return {
        "message": "Dokument został usunięty.",
        "filename": filename,
        "removed_chunks": removed_chunks,
    }


@app.get("/documents/{filename}/extract")
def extract_document(filename: str) -> dict[str, Any]:
    try:
        return extract_text_from_pdf(safe_pdf_path(filename))
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/documents/{filename}/chunks")
def get_document_chunks(
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict[str, Any]:
    check_chunk_parameters(chunk_size, overlap)
    extracted, chunks = read_and_chunk(filename, chunk_size, overlap)
    return {
        "filename": filename,
        "pages_count": extracted["pages_count"],
        "chunk_size": chunk_size,
        "overlap": overlap,
        "chunks_count": len(chunks),
        "chunks": chunks,
    }


@app.get("/embeddings/test")
def test_embedding(text: str = "scientific language model") -> dict[str, Any]:
    embedding = generate_embedding(text)
    return {
        "text": text,
        "model": MODEL_NAME,
        "embedding_dimension": len(embedding),
        "embedding_preview": embedding[:10],
    }


@app.get("/documents/{filename}/embeddings")
def get_document_embeddings(
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict[str, Any]:
    check_chunk_parameters(chunk_size, overlap)
    extracted, chunks = read_and_chunk(filename, chunk_size, overlap)
    embedded = generate_embeddings_for_chunks(chunks)
    return {
        "filename": filename,
        "pages_count": extracted["pages_count"],
        "chunks_count": len(embedded),
        "model": MODEL_NAME,
        "embedding_dimension": embedded[0]["embedding_dimension"] if embedded else None,
        "embeddings": [
            {
                "chunk_id": chunk["chunk_id"],
                "page_number": chunk["page_number"],
                "embedding_dimension": chunk["embedding_dimension"],
                "embedding_preview": chunk["embedding"][:10],
            }
            for chunk in embedded
        ],
    }


@app.post("/documents/{filename}/index")
def index_document(
    filename: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict[str, Any]:
    check_chunk_parameters(chunk_size, overlap)
    try:
        return index_pdf(filename, chunk_size, overlap)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Indeksowanie nie powiodło się: {exc}") from exc


@app.post("/documents/index-all")
def index_all_documents(
    chunk_size: int = 1000,
    overlap: int = 150,
) -> dict[str, Any]:
    check_chunk_parameters(chunk_size, overlap)

    results = []
    errors = []
    for file_path in sorted(PDF_DIR.glob("*.pdf"), key=lambda item: item.name.lower()):
        try:
            results.append(index_pdf(file_path.name, chunk_size, overlap))
        except Exception as exc:
            errors.append({"filename": file_path.name, "error": str(exc)})

    return {
        "documents_processed": len(results),
        "documents_failed": len(errors),
        "results": results,
        "errors": errors,
        "collection_count": get_collection_count(),
    }


@app.get("/search")
def search_documents(
    query: str,
    top_k: int = 5,
    filename: str | None = None,
) -> dict[str, Any]:
    if not query.strip():
        raise HTTPException(status_code=400, detail="Zapytanie nie może być puste.")
    if top_k < 1 or top_k > 15:
        raise HTTPException(status_code=400, detail="top_k musi mieścić się w zakresie 1–15.")
    if filename:
        safe_pdf_path(filename)

    query_embedding = generate_embedding(query)
    results = search_similar_chunks(query_embedding, top_k, filename)
    return {
        "query": query,
        "top_k": top_k,
        "filename": filename,
        "results_count": len(results),
        "results": results,
    }


@app.get("/vector-store/status")
def vector_store_status() -> dict[str, Any]:
    return {
        "collection": COLLECTION_NAME,
        "records_count": get_collection_count(),
        "embedding_model": MODEL_NAME,
    }


@app.post("/ask/prompt")
def preview_rag_prompt(request: AskRequest) -> dict[str, Any]:
    query_for_search = request.search_query or (generate_search_query(request.question) if request.rewrite_query else request.question.strip())
    embedding = generate_embedding(query_for_search)
    results = search_similar_chunks(embedding, request.top_k * 3, request.filename)
    sources = prepare_sources(select_sources(results, request.top_k))
    return {
        "question": request.question,
        "search_query": query_for_search,
        "prompt": build_rag_prompt(request.question, sources),
        "sources": sources,
    }


@app.post("/ask")
def ask_question(request: AskRequest) -> dict[str, Any]:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Pytanie nie może być puste.")
    if request.filename:
        safe_pdf_path(request.filename)

    query_for_search = request.search_query or (generate_search_query(question) if request.rewrite_query else question)
    query_embedding = generate_embedding(query_for_search)
    search_results = search_similar_chunks(
        query_embedding=query_embedding, top_k=request.top_k * 3, filename=request.filename)
    sources = prepare_sources(select_sources(search_results, request.top_k))

    if not sources:
        return {
            "question": question,
            "search_query": query_for_search,
            "top_k": request.top_k,
            "filename": request.filename,
            "answer": "Nie znaleziono wystarczających informacji w dokumentach.",
            "citations": [],
            "sources": [],
            "cited_sources": [],
            "invalid_citations": [],
            "uncited_sentences": [],
        }

    prompt = build_rag_prompt(question, sources)
    try:
        answer = generate_llm_answer(prompt)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Błąd generowania odpowiedzi: {exc}") from exc

    citation_analysis = analyze_citations(answer, sources)
    return {
        "question": question,
        "search_query": query_for_search,
        "top_k": request.top_k,
        "filename": request.filename,
        "answer": answer,
        "citations": citation_analysis["cited_sources"],
        "sources": sources,
        **citation_analysis,
    }
