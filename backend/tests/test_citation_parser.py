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
    assert result["uncited_sentences"] == ["Pierwsze zdanie. [9]", "Drugie bez źródła."]
    assert result["cited_sources"] == []


def test_no_information_response_needs_no_citation():
    result = analyze_citations("Nie znaleziono wystarczających informacji w dokumentach.", [])
    assert not result["uncited_sentences"]


def test_multiple_reference_formats_in_one_sentence():
    sources = [{"source_number": number} for number in range(1, 4)]
    result = analyze_citations("Pierwsze twierdzenie. [1][2] Drugie. [1, 3]", sources)
    assert [source["source_number"] for source in result["cited_sources"]] == [1, 2, 3]
    assert result["invalid_citations"] == []
    assert result["uncited_sentences"] == []


def test_grouped_valid_and_invalid_citations():
    result = analyze_citations("Twierdzenie [1, 4].", [{"source_number": 1}])
    assert result["invalid_citations"] == [4]
    assert result["cited_sources"] == [{"source_number": 1}]
    assert result["uncited_sentences"] == []


def test_answer_without_references_is_reported():
    result = analyze_citations("Zdanie bez źródła.", [{"source_number": 1}])
    assert result["uncited_sentences"] == ["Zdanie bez źródła."]


def test_parenthetical_abbreviations_do_not_create_uncited_sentences():
    answer = ("Specjalne tokeny nazywają się tokenami refleksji (ang. *reflection tokens*) [2, 3]. "
              "Są one klasyfikowane na tokeny pobierania (ang. *retrieval tokens*) "
              "oraz tokeny krytyki (ang. *critique tokens*) [5].")
    result = analyze_citations(answer, [{"source_number": n} for n in (2, 3, 5)])
    assert result["uncited_sentences"] == []
    assert result["invalid_citations"] == []


def test_uncited_sentence_with_abbreviation_still_warns():
    result = analyze_citations("Metoda (ang. method) nie ma źródła. Drugie zdanie [1].", [{"source_number": 1}])
    assert result["uncited_sentences"] == ["Metoda (ang. method) nie ma źródła."]


def test_common_abbreviations_do_not_detach_citations():
    result = analyze_citations("Wyniki np. dla modeli RAG są zróżnicowane [1].", [{"source_number": 1}])
    assert not result["uncited_sentences"]


def test_numbered_list_lead_in_is_attached_to_cited_items():
    answer = "Trzy czynności:\n1. Pierwsza czynność [1].\n2. Druga czynność [2].\n3. Trzecia czynność [3]."
    result = analyze_citations(answer, [{"source_number": n} for n in (1, 2, 3)])
    assert result["uncited_sentences"] == []


def test_numbered_list_still_warns_for_uncited_item():
    answer = "Czynności:\n1. Pierwsza czynność [1].\n2. Druga czynność bez źródła."
    result = analyze_citations(answer, [{"source_number": 1}])
    assert result["uncited_sentences"] == ["2. Druga czynność bez źródła."]
