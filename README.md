# RAG Science Assistant

Aplikacja do semantycznego przeszukiwania publikacji naukowych PDF i generowania odpowiedzi z cytowaniami.

## Funkcje

- przesyłanie plików PDF,
- pobieranie publikacji z arXiv po identyfikatorze,
- ekstrakcja tekstu z numerami stron (PyMuPDF),
- dzielenie tekstu na fragmenty (chunking z overlapem),
- generowanie embeddingów przez SentenceTransformers,
- indeksowanie i wyszukiwanie w ChromaDB,
- opcjonalny katalog metadanych dokumentów w PostgreSQL,
- budowanie promptu z użyciem LangChain Core,
- generowanie angielskiego zapytania wyszukiwawczego dla pytań w języku naturalnym,
- odpowiedzi Gemini na podstawie odnalezionych fragmentów,
- numerowane cytowania z nazwą pliku i numerem strony oraz oznaczenie cytowanych fragmentów,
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
GEMINI_MODEL=gemini-3.5-flash-lite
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

### PostgreSQL i ponowne indeksowanie

Przesłanie PDF lub import z arXiv dla istniejącej nazwy kończy się komunikatem o konflikcie; istniejący dokument nie jest nadpisywany. Aby wgrać inną wersję pod tą samą nazwą, należy najpierw usunąć poprzedni dokument, a następnie dodać i zaindeksować nowy.

PostgreSQL przechowuje metadane plików: nazwę, rozmiar, sposób dodania i opcjonalny identyfikator arXiv. Pliki PDF pozostają na dysku, a fragmenty i embeddingi w ChromaDB. Aby włączyć katalog, uruchom własny serwer PostgreSQL lub użyj pliku `compose.yaml`. Przykład w PowerShell, po zainstalowaniu Docker Desktop:

```powershell
$env:POSTGRES_PASSWORD = 'lokalne-haslo-testowe'
docker compose up -d
```

Następnie ustaw w `backend/.env` parametr `DATABASE_URL=postgresql://rag_user:lokalne-haslo-testowe@localhost:5432/rag_science`. Używaj własnego hasła i nie publikuj pliku `.env`. Po uruchomieniu aplikacja tworzy tabelę i rejestruje również wcześniej dodane pliki. Bez `DATABASE_URL` katalog PostgreSQL jest wyłączony.

Po zmianie algorytmu podziału, aby zastosować limit modelu wynoszący 128 tokenów do zapisanych dokumentów, wybierz **Indeksuj wszystkie**. Zastąpi to dotychczasowe fragmenty w indeksie ChromaDB. Istniejący `GEMINI_MODEL` w pliku `backend/.env` ma pierwszeństwo przed nowym ustawieniem domyślnym; w razie potrzeby należy go samodzielnie zmienić.


## Testy

Z katalogu `backend`, przy aktywnym środowisku:

```bash
pytest
```

## Licencja

Kod źródłowy projektu jest udostępniony na licencji GNU Affero General Public License w wersji 3.0 (AGPL-3.0-only). Pełny tekst licencji znajduje się w pliku [LICENSE](LICENSE).

Projekt korzysta z biblioteki PyMuPDF, udostępnianej na licencji AGPL lub na warunkach licencji komercyjnej jej dostawcy. Pozostałe zależności oraz wykorzystywane usługi zewnętrzne podlegają własnym licencjom i warunkom. Licencja kodu projektu nie nadaje praw do publikacji naukowych dodawanych przez użytkowników.
