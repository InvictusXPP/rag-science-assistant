# Notatki projektowe

## Cel

System umożliwia semantyczne przeszukiwanie publikacji naukowych w formacie PDF i przygotowanie odpowiedzi na podstawie wybranych fragmentów dokumentów.

## Technologie

- Aplikacja kliencka: React, Vite, JavaScript i CSS.
- Aplikacja serwerowa: Python, FastAPI i Uvicorn.
- Odczyt PDF: PyMuPDF.
- Embeddingi: Sentence Transformers, model `paraphrase-multilingual-MiniLM-L12-v2`.
- Wyszukiwanie wektorowe: ChromaDB.
- Katalog metadanych dokumentów: opcjonalny PostgreSQL.
- Przygotowanie promptu: LangChain Core.
- Model językowy: Gemini API.

## Przetwarzanie dokumentów

Dokumenty są dodawane jako pliki PDF lub pobierane z arXiv. Tekst jest odczytywany strona po stronie i dzielony na fragmenty z uwzględnieniem limitu 128 tokenów modelu embeddingów. Wektory, tekst i metadane fragmentów są zapisywane w ChromaDB. PostgreSQL może przechowywać metadane plików po ustawieniu `DATABASE_URL`.

## Odpowiedzi i źródła

Pytanie można przeformułować przed wyszukiwaniem. System pobiera fragmenty, przekazuje je do modelu i analizuje numery cytowań w otrzymanej odpowiedzi. Interfejs rozróżnia fragmenty wyszukane i przywołane w odpowiedzi. Trafność odpowiedzi i cytowań wymaga weryfikacji z publikacją.

## Testowanie

Testy jednostkowe znajdują się w katalogu `backend/tests`. Uruchomienie aplikacji oraz konfigurację bazy opisano w pliku `README.md`.
