from app.services.source_selection import select_sources


def fragment(name, page, start, end):
    return {"id": f"{name}-{page}-{start}", "metadata": {
        "filename": name, "page_number": page, "start_char": start, "end_char": end,
    }}


def test_removes_high_overlap_and_preserves_order_until_top_k():
    first = fragment("a.pdf", 1, 0, 100)
    duplicate = fragment("a.pdf", 1, 10, 90)
    different = fragment("a.pdf", 1, 90, 190)
    next_page = fragment("a.pdf", 2, 0, 100)
    assert select_sources([first, duplicate, different, next_page], 2) == [first, different]


def test_different_documents_and_pages_are_not_duplicates():
    first = fragment("a.pdf", 1, 0, 100)
    other_page = fragment("a.pdf", 2, 0, 100)
    other_document = fragment("b.pdf", 1, 0, 100)
    assert select_sources([first, other_page, other_document], 3) == [first, other_page, other_document]


def test_missing_or_invalid_offsets_are_not_silently_removed():
    first = fragment("a.pdf", 1, 0, 100)
    missing = {"id": "missing", "metadata": {"filename": "a.pdf", "page_number": 1}}
    invalid = fragment("a.pdf", 1, 100, 100)
    assert select_sources([first, missing, invalid], 3) == [first, missing, invalid]
