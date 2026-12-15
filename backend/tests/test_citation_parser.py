from app.services.citation_parser import analyze_citations


def test_valid_citations_preserve_source_numbers():
    sources = [{"source_number": 1}, {"source_number": 2}, {"source_number": 3}]
    result = analyze_citations("Pierwsze zdanie. [3] Drugie zdanie. [1]", sources)
    assert [s["source_number"] for s in result["cited_sources"]] == [1, 3]
    assert result["invalid_citations"] == []
    assert result["uncited_sentences"] == []


def test_invalid_and_missing_citations_are_reported():
    result = analyze_citations("Pierwsze zdanie. [9] Drugie bez źródła.", [{"source_number": 1}])
    assert result["invalid_citations"] == [9]
    assert result["uncited_sentences"] == ["Drugie bez źródła."]
    assert result["cited_sources"] == []


def test_no_information_response_needs_no_citation():
    result = analyze_citations("Nie znaleziono wystarczających informacji w dokumentach.", [])
    assert not result["uncited_sentences"]
