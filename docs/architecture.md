# Architektura systemu

## Komponenty

1. **React + Vite** — interfejs użytkownika i wywołania API.
2. **FastAPI** — przyjmuje pliki, obsługuje dokumenty, indeksowanie i pytania.
3. **PyMuPDF** — ekstrakcja tekstu ze stron PDF.
4. **SentenceTransformers** — generowanie wektorowych reprezentacji tekstu.
5. **ChromaDB** — trwałe przechowywanie embeddingów, fragmentów i metadanych.
6. **Gemini API** — tworzenie angielskiego zapytania wyszukiwawczego i generowanie odpowiedzi.

## Pipeline indeksowania

PDF → ekstrakcja tekstu per strona → podział na chunki → embeddingi → ChromaDB.

Każdy rekord zawiera tekst fragmentu oraz metadane: nazwę pliku, identyfikator chunka, numer strony i pozycje znaków.

## Pipeline odpowiadania

Pytanie użytkownika → generowanie angielskiego zapytania wyszukiwawczego → embedding pytania → wyszukiwanie najbliższych fragmentów → prompt z kontekstem → Gemini → odpowiedź, cytowania i fragmenty źródłowe.

## Decyzje

- Fragmenty tworzone są osobno w obrębie każdej strony, aby zachować numer strony dla cytowań.
- Parametry domyślne to `chunk_size=1000` i `overlap=150`.
- Model embeddingów: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- Kolekcja ChromaDB: `scientific_publications`.
- Wyszukiwanie może obejmować całą bazę lub pojedynczy dokument.
- Frontend komunikuje się z backendem przez proxy Vite pod ścieżką `/api`, dzięki czemu nie trzeba wpisywać publicznego adresu portu Codespaces w kodzie React.
