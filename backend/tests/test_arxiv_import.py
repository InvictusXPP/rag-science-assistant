import pytest
import httpx
from app.services.arxiv_import import normalize_arxiv_id, download_arxiv_pdf


@pytest.mark.parametrize("value,expected", [
    ("2005.11401", "2005.11401"),
    ("https://arxiv.org/abs/2005.11401v2", "2005.11401v2"),
    ("https://arxiv.org/pdf/2005.11401.pdf", "2005.11401"),
    ("hep-th/9901001", "hep-th/9901001"),
])
def test_normalize_arxiv(value, expected):
    assert normalize_arxiv_id(value) == expected


@pytest.mark.parametrize("value", ["../test", "https://evil.example/1234.1234", "2005.11401?x=1"])
def test_reject_arbitrary_urls(value):
    with pytest.raises(ValueError):
        normalize_arxiv_id(value)


def test_import_and_duplicate(tmp_path, monkeypatch):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, content=b"%PDF-1.4\nexample"))
    client = httpx.Client(transport=transport)
    monkeypatch.setattr(httpx, "stream", lambda method, url, **kwargs: client.stream(method, url, **kwargs))
    result = download_arxiv_pdf("2005.11401", tmp_path)
    assert (tmp_path / result["filename"]).read_bytes().startswith(b"%PDF-")
    with pytest.raises(FileExistsError):
        download_arxiv_pdf("2005.11401", tmp_path)
    client.close()
