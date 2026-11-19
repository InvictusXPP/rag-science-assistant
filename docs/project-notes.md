# Notatki projektowe do pracy inżynierskiej

## Cel

System ma umożliwiać semantyczne przeszukiwanie publikacji naukowych w PDF i generowanie odpowiedzi opartych na źródłach z cytowaniem nazwy pliku oraz numeru strony.

## Odtworzony stos technologiczny

- Frontend: React, Vite, JavaScript, CSS.
- Backend: Python, FastAPI, Uvicorn.
- PDF: PyMuPDF.
- Embeddingi: SentenceTransformers, `paraphrase-multilingual-MiniLM-L12-v2`.
- Baza wektorowa: ChromaDB.
- LLM: Gemini API.
- Środowisko developerskie: GitHub Codespaces, Git.

## Historia problemów z zachowanego kontekstu rozmowy

### Pytania po polsku i publikacje po angielsku

Początkowo wykorzystywany był model `all-MiniLM-L6-v2`. W testach pytania w języku polskim zadawane do angielskich publikacji nie zawsze prowadziły do trafnych wyników. Następnie zmieniono embedding model na wielojęzyczny `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

Dodatkowo dodano etap `generate_search_query()`, który przekształca pytanie w krótkie angielskie zapytanie semantyczne.

Przykład z testów:
- Pytanie: `Czym jest BERT?`
- Zapytanie: `BERT bidirectional encoder representations transformers pre-training language understanding`
- Wyniki z `bert_2018.pdf` miały odległości: około `0.4925`, `0.5558`, `0.6000`.

Wcześniejszy nietrafny przypadek zwracał fragment z `rag_lewis_2020.pdf`, gdzie BERT był wymieniony w bibliografii. Pokazało to, że system może znaleźć tematycznie podobną wzmiankę, która nie odpowiada na pytanie. To uzasadnia testy jakości retrievalu i ostrożną interpretację cytowań.

### Konfiguracja Gemini

Wystąpił problem z błędem informującym o braku `GEMINI_API_KEY`, ponieważ plik `.env` nie znajdował się w ścieżce oczekiwanej przez backend. W odtworzonej wersji backend ładuje `backend/.env`. Sekrety nie powinny być commitowane do repozytorium.

### Codespaces i porty

Backend uruchamiany był komendą:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Frontend React/Vite działa na porcie `5173`. Frontend korzysta z proxy Vite do backendu pod `http://127.0.0.1:8000`.

### Interfejs

Ustalony kierunek wyglądu:
- czarne, szare i białe kolory,
- minimalistyczne panele,
- lewa kolumna z uploadem i indeksowaniem,
- środkowy panel z wyszukiwaniem, odpowiedzią i cytowaniami,
- prawa kolumna z listą dokumentów i statystykami,
- ograniczenie wysokości desktopowego układu do `100dvh`,
- wewnętrzne przewijanie listy dokumentów i wyników,
- długie nazwy dokumentów zawijane wewnątrz panelu.

## Co należy jeszcze zweryfikować po odtworzeniu

1. Zainstalować zależności w czystym środowisku.
2. Przetestować upload PDF i ekstrakcję tekstu.
3. Zaindeksować ponownie wszystkie potrzebne dokumenty.
4. Sprawdzić odpowiedzi z cytowaniami na kilku publikacjach.
5. Dodać własny zestaw pytań testowych i ocenić trafność źródeł.
6. Rozważyć próg odrzucania słabych wyników, po eksperymentalnym ustaleniu jego wartości.
7. Zmierzyć czas indeksowania i odpowiedzi.
8. Sprawdzić przypadki PDF-ów skanowanych, pustych i uszkodzonych.
