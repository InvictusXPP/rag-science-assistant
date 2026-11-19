# RAG Science Assistant

Aplikacja do semantycznego przeszukiwania publikacji naukowych PDF i generowania odpowiedzi z cytowaniami. Projekt został odtworzony na podstawie zachowanego kontekstu prac nad aplikacją; nie jest kopią odzyskaną z repozytorium GitHub.

## Funkcje

- przesyłanie plików PDF,
- ekstrakcja tekstu z numerami stron (PyMuPDF),
- dzielenie tekstu na fragmenty (chunking z overlapem),
- generowanie embeddingów przez SentenceTransformers,
- indeksowanie i wyszukiwanie w ChromaDB,
- generowanie angielskiego zapytania wyszukiwawczego dla pytań w języku naturalnym,
- odpowiedzi Gemini na podstawie odnalezionych fragmentów,
- cytowania z nazwą pliku i numerem strony,
- minimalistyczny interfejs React/Vite w odcieniach czerni, szarości i bieli.

## Struktura

```text
rag-science-assistant/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── services/
│   │   └── data/
│   │       ├── pdfs/
│   │       └── chroma/
│   ├── tests/
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── docs/
```

## Wymagania

- Python 3.10 lub nowszy (zalecany Python 3.12)
- Node.js 20 lub nowszy i npm
- klucz Gemini API, jeżeli mają być generowane odpowiedzi przez LLM

## Uruchomienie backendu

W terminalu 1, z katalogu głównego projektu:

```bash
cd backend
python -m venv .venv
```

Aktywacja środowiska:

Linux/macOS/Codespaces:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Instalacja zależności:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Utwórz plik `backend/.env` na podstawie `backend/.env.example` i wpisz swój klucz:

```env
GEMINI_API_KEY=TU_WSTAW_SWÓJ_KLUCZ
GEMINI_MODEL=gemini-2.5-flash
```

Nie umieszczaj prawdziwego klucza w repozytorium Git.

Uruchom API z katalogu `backend`:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Dokumentacja API będzie dostępna pod `http://127.0.0.1:8000/docs`. W Codespaces otwórz port 8000, jeśli chcesz korzystać ze Swaggera.

## Uruchomienie frontendu

W terminalu 2, z katalogu głównego projektu:

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

W Codespaces otwórz port 5173 w zakładce **Ports**. Frontend korzysta z proxy Vite (`/api`), które przekazuje żądania do backendu na porcie 8000.

## Pierwsze użycie

1. Uruchom backend i frontend.
2. Otwórz frontend.
3. Prześlij publikację PDF w lewym panelu.
4. W sekcji indeksowania wybierz dokument i kliknij **Indeksuj dokument** albo użyj **Indeksuj wszystkie**.
5. W środkowym panelu wpisz pytanie.
6. Opcjonalnie ogranicz wyszukiwanie do jednego dokumentu i ustaw `top-k`.
7. Odczytaj odpowiedź, cytowania i rozwijane fragmenty źródłowe.

Pierwsze uruchomienie modelu embeddingów może potrwać dłużej, ponieważ biblioteka pobiera model. Dokumenty PDF i baza ChromaDB są przechowywane lokalnie w `backend/app/data/`; katalogi te są wykluczone z Git.

## Testy

Z katalogu `backend`, przy aktywnym środowisku:

```bash
pytest
```

## Ważne ograniczenia

- Cytowania wskazują dokument i stronę źródłową, ale należy sprawdzać, czy treść cytatu rzeczywiście wspiera odpowiedź.
- Wartości `distance` są zależne od modelu i konfiguracji; nie należy traktować ich jako uniwersalnego prawdopodobieństwa poprawności.
- Wersja bazowa indeksuje tekstowy PDF. Skanowane dokumenty bez warstwy tekstowej wymagają OCR.
- Do produkcyjnego wdrożenia należy dodać uwierzytelnianie, limity uploadu, zarządzanie zadaniami indeksowania i monitoring kosztów API.
