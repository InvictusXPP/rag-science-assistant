from app.services.prompt_builder import build_rag_prompt, detect_answer_language


def test_detect_polish_question_without_diacritics():
    assert detect_answer_language("Czym jest BERT?") == "Polish"


def test_detect_english_question():
    assert detect_answer_language("What is BERT?") == "English"


def test_prompt_contains_source_and_question():
    prompt = build_rag_prompt(
        "Czym jest BERT?",
        [
            {
                "source_number": 1,
                "filename": "bert_2018.pdf",
                "page_number": 1,
                "chunk_id": "chunk_1",
                "text": "BERT stands for Bidirectional Encoder Representations from Transformers.",
                "distance": 0.4,
            }
        ],
    )
    assert "Czym jest BERT?" in prompt
    assert "bert_2018.pdf" in prompt
    assert "Answer language: Polish" in prompt
