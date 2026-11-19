# Plan testów

## Testy jednostkowe

Testy modułu `chunker.py` sprawdzają:
- poprawny podział tekstu,
- zachowanie overlapu,
- obsługę pustego tekstu,
- walidację parametrów,
- zachowanie numerów stron w chunkach.

Testy `prompt_builder.py` sprawdzają:
- rozpoznanie polskiego pytania bez polskich znaków diakrytycznych,
- rozpoznanie angielskiego pytania,
- obecność pytania i źródeł w promptcie.

Uruchomienie:

```bash
cd backend
pytest
```

## Testy integracyjne do wykonania ręcznie

1. `GET /health` zwraca `{"status":"ok"}`.
2. `POST /documents/upload` zapisuje poprawny PDF.
3. `GET /documents/{filename}/extract` zwraca tekst i numery stron.
4. `GET /documents/{filename}/chunks` zwraca fragmenty i parametry.
5. `POST /documents/{filename}/index` zapisuje fragmenty w ChromaDB.
6. `GET /vector-store/status` pokazuje liczbę rekordów.
7. `GET /search?query=...` zwraca fragmenty związane z zapytaniem.
8. `POST /ask` zwraca odpowiedź, cytowania i źródła.
9. Pytanie spoza zakresu dokumentów nie powinno być uzupełniane wiedzą spoza kontekstu.
10. Usunięcie dokumentu usuwa plik PDF i jego rekordy z bazy wektorowej.

## Przykładowe zapytanie

```json
{
  "question": "Czym jest BERT?",
  "top_k": 5,
  "filename": "bert_2018.pdf"
}
```

Wyniki należy oceniać nie tylko po płynności odpowiedzi, ale przede wszystkim po tym, czy wskazane fragmenty rzeczywiście wspierają podane twierdzenia.
