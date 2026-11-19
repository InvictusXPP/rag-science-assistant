import pytest

from app.services.chunker import create_chunks_from_pages, split_text_into_chunks


def test_split_text_returns_overlap():
    text = "a" * 25
    chunks = split_text_into_chunks(text, chunk_size=10, overlap=3)
    assert [len(chunk["text"]) for chunk in chunks] == [10, 10, 10, 4]
    assert chunks[1]["start_char"] == 7


def test_empty_text_returns_no_chunks():
    assert split_text_into_chunks("") == []


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        split_text_into_chunks("text", chunk_size=10, overlap=10)


def test_create_chunks_preserves_page_numbers():
    chunks = create_chunks_from_pages(
        [{"page_number": 2, "text": "First page text"}, {"page_number": 5, "text": "Second page text"}],
        chunk_size=100,
        overlap=10,
    )
    assert [chunk["page_number"] for chunk in chunks] == [2, 5]
    assert [chunk["chunk_id"] for chunk in chunks] == ["chunk_1", "chunk_2"]
