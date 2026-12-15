import pytest

from app.services.chunker import create_chunks_from_pages, split_text_into_chunks, limit_chunks_to_model_tokens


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


def test_token_limit_splits_without_losing_page_offsets():
    class Tokenizer:
        def num_special_tokens_to_add(self, pair=False):
            return 2
        def __call__(self, text, **kwargs):
            if kwargs.get("return_offsets_mapping"):
                return {"offset_mapping": [(i, i + 1) for i in range(len(text))]}
            return {"input_ids": list(range(len(text) + 2))}

    page = "  abcdefghi  "
    chunks = create_chunks_from_pages([{"page_number": 4, "text": page}], 100, 10)
    result = limit_chunks_to_model_tokens(chunks, Tokenizer(), 6)
    assert [c["text"] for c in result] == ["abcd", "efgh", "i"]
    assert all(page[c["start_char"]:c["end_char"]] == c["text"] for c in result)
    assert all(c["page_number"] == 4 for c in result)
