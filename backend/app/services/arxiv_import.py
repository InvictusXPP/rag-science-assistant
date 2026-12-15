"""Download a single arXiv paper without fetching arbitrary URLs."""
import re
from pathlib import Path
import httpx

ARXIV_ID = re.compile(r"(?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?", re.I)
MAX_BYTES = 30 * 1024 * 1024


def normalize_arxiv_id(value: str) -> str:
    value = value.strip()
    value = re.sub(r"^https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/", "", value, flags=re.I)
    value = re.sub(r"\.pdf$", "", value, flags=re.I)
    if not ARXIV_ID.fullmatch(value):
        raise ValueError("Podaj prawidłowy identyfikator arXiv, np. 2005.11401.")
    return value


def download_arxiv_pdf(identifier: str, directory: Path) -> dict:
    paper_id = normalize_arxiv_id(identifier)
    filename = f"arxiv-{paper_id.replace('/', '-')}.pdf"
    path = directory / filename
    if path.exists():
        raise FileExistsError(f"Dokument {filename} już istnieje.")
    content = bytearray()
    with httpx.stream("GET", f"https://arxiv.org/pdf/{paper_id}", timeout=45,
                      follow_redirects=False, headers={"User-Agent": "RAGScienceAssistant/1.0"}) as response:
        response.raise_for_status()
        for block in response.iter_bytes():
            content.extend(block)
            if len(content) > MAX_BYTES:
                raise ValueError("Plik przekracza limit 30 MB.")
    if not content.startswith(b"%PDF-"):
        raise ValueError("Serwis nie zwrócił prawidłowego pliku PDF.")
    with path.open("xb") as output:
        output.write(content)
    return {"filename": filename, "size_bytes": len(content), "arxiv_id": paper_id}
