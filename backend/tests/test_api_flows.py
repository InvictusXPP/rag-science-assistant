import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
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


def test_ask_removes_overlapping_fragments_before_numbering(monkeypatch):
    monkeypatch.setattr(main, 'generate_embedding', lambda query: [1.0, 0.0])
    candidates = [
        {'id': 'a', 'text': 'First', 'metadata': {'filename': 'a.pdf', 'page_number': 1, 'chunk_id': 'a', 'start_char': 0, 'end_char': 100}, 'distance': 0.1},
        {'id': 'b', 'text': 'Duplicate', 'metadata': {'filename': 'a.pdf', 'page_number': 1, 'chunk_id': 'b', 'start_char': 5, 'end_char': 95}, 'distance': 0.2},
        {'id': 'c', 'text': 'Different', 'metadata': {'filename': 'a.pdf', 'page_number': 1, 'chunk_id': 'c', 'start_char': 100, 'end_char': 200}, 'distance': 0.3},
    ]
    calls = []
    monkeypatch.setattr(main, 'search_similar_chunks', lambda **kwargs: calls.append(kwargs) or candidates)
    monkeypatch.setattr(main, 'generate_llm_answer', lambda prompt: 'Statement. [2]')
    result = main.ask_question(main.AskRequest(question='Question?', top_k=2, rewrite_query=False))
    assert calls[0]['top_k'] == 6
    assert [source['chunk_id'] for source in result['sources']] == ['a', 'c']
    assert [source['chunk_id'] for source in result['cited_sources']] == ['c']


def test_preview_and_answer_use_the_same_semantic_search(monkeypatch):
    calls = []
    monkeypatch.setattr(main, 'generate_embedding', lambda query: [1.0, 0.0])
    def search(*args, **kwargs):
        calls.append((args, kwargs))
        return [{'id': 'a', 'text': 'First', 'metadata': {'filename': 'a.pdf', 'page_number': 1, 'chunk_id': 'a'}, 'distance': 0.1}]
    monkeypatch.setattr(main, 'search_similar_chunks', search)
    monkeypatch.setattr(main, 'generate_llm_answer', lambda prompt: 'Statement. [1]')
    request = main.AskRequest(question='Question?', top_k=2, rewrite_query=False)
    preview = main.preview_rag_prompt(request)
    result = main.ask_question(request)
    assert len(calls) == 2
    assert calls[0][0] == ([1.0, 0.0], 6, None)
    assert calls[1][1] == {'query_embedding': [1.0, 0.0], 'top_k': 6, 'filename': None}
    assert preview['sources'] == result['sources']


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/documents/test.pdf/chunks'),
    ('GET', '/documents/test.pdf/embeddings'),
    ('POST', '/documents/test.pdf/index'),
    ('POST', '/documents/index-all'),
])
@pytest.mark.parametrize('params', [
    {'chunk_size': 0, 'overlap': 0},
    {'chunk_size': -1, 'overlap': 0},
    {'chunk_size': 10, 'overlap': -1},
    {'chunk_size': 10, 'overlap': 10},
    {'chunk_size': 10, 'overlap': 11},
    {'chunk_size': 'abc', 'overlap': 0},
    {'chunk_size': 10, 'overlap': 'abc'},
])
def test_invalid_chunk_parameters_return_400_before_processing(method, path, params, monkeypatch, tmp_path):
    def unexpected(*args, **kwargs):
        raise AssertionError('Invalid parameters must not start processing')
    monkeypatch.setattr(main, 'PDF_DIR', tmp_path)
    monkeypatch.setattr(main, 'read_and_chunk', unexpected)
    monkeypatch.setattr(main, 'index_pdf', unexpected)
    with TestClient(main.app) as client:
        response = client.request(method, path, params=params)
    assert response.status_code == 400
    assert isinstance(response.json()['detail'], str)


@pytest.mark.parametrize(('method', 'path'), [
    ('GET', '/documents/test.pdf/chunks'),
    ('GET', '/documents/test.pdf/embeddings'),
    ('POST', '/documents/test.pdf/index'),
    ('POST', '/documents/index-all'),
])
def test_valid_chunk_parameters_are_accepted(method, path, monkeypatch, tmp_path):
    monkeypatch.setattr(main, 'PDF_DIR', tmp_path)
    monkeypatch.setattr(main, 'read_and_chunk', lambda *args: ({'pages_count': 1}, []))
    monkeypatch.setattr(main, 'index_pdf', lambda *args: {'indexed_chunks': 0})
    monkeypatch.setattr(main, 'get_collection_count', lambda: 0)
    with TestClient(main.app) as client:
        response = client.request(method, path, params={'chunk_size': 1, 'overlap': 0})
    assert response.status_code == 200


def test_other_request_validation_still_returns_422():
    with TestClient(main.app) as client:
        response = client.post('/ask', json={'question': ''})
    assert response.status_code == 422
