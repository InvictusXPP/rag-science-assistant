import pytest
from fastapi import HTTPException
from app import main


def test_ask_separates_retrieved_cited_and_invalid(monkeypatch):
    monkeypatch.setattr(main, 'generate_embedding', lambda query: [1.0, 0.0])
    monkeypatch.setattr(main, 'search_similar_chunks', lambda **kwargs: [
        {'id': 'a', 'text': 'First', 'metadata': {'filename': 'a.pdf', 'page_number': 1, 'chunk_id': 'a'}, 'distance': 0.1},
        {'id': 'b', 'text': 'Second', 'metadata': {'filename': 'b.pdf', 'page_number': 2, 'chunk_id': 'b'}, 'distance': 0.2},
    ])
    monkeypatch.setattr(main, 'generate_llm_answer', lambda prompt: 'Supported statement. [2] Another statement. [9]')
    monkeypatch.setattr(main, 'generate_search_query', lambda question: (_ for _ in ()).throw(AssertionError('rewrite disabled')))
    result = main.ask_question(main.AskRequest(question='Question?', rewrite_query=False))
    assert result['search_query'] == 'Question?'
    assert len(result['sources']) == 2
    assert [source['source_number'] for source in result['cited_sources']] == [2]
    assert result['invalid_citations'] == [9]


def test_arxiv_api_rejects_non_arxiv_url():
    with pytest.raises(HTTPException) as error:
        main.import_arxiv_document(main.ArxivRequest(identifier='http://localhost/secret'))
    assert error.value.status_code == 400
