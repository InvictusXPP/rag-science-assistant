# Uruchomienie projektu po pobraniu z GitHub

Poniższa instrukcja dotyczy systemu Windows i terminala PowerShell.

## 1. Wymagania

Zainstaluj przed rozpoczęciem:

- Git,
- Python 3.10 lub nowszy,
- Node.js 20 lub nowszy,
- klucz Gemini API, jeśli aplikacja ma generować odpowiedzi.

Sprawdź, czy Python i Node.js są dostępne w terminalu:

```powershell
python --version
node --version
npm --version
```

## 2. Pobranie projektu

Wybierz katalog roboczy i sklonuj repozytorium:

```powershell
git clone ADRES_REPOZYTORIUM
cd rag-science-assistant
```

Zamiast `ADRES_REPOZYTORIUM` wpisz adres swojego repozytorium GitHub, np. `https://github.com/uzytkownik/rag-science-assistant.git`.

## 3. Konfiguracja backendu

Otwórz pierwszy terminal PowerShell w katalogu głównym projektu i utwórz środowisko Pythona:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Utwórz plik `.env` na podstawie przykładu:

```powershell
Copy-Item .env.example .env
```

Otwórz plik `backend/.env` i ustaw własny klucz:

```env
GEMINI_API_KEY=TU_WKLEJ_SWOJ_KLUCZ
GEMINI_MODEL=gemini-3.5-flash-lite
```

Uruchom backend:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Po uruchomieniu API działa pod adresem `http://127.0.0.1:8000`. Dokumentacja endpointów jest dostępna pod `http://127.0.0.1:8000/docs`.

## 4. Konfiguracja frontendu

Otwórz drugi terminal PowerShell w katalogu głównym projektu i wykonaj:

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Otwórz w przeglądarce adres wyświetlony przez Vite, zwykle:

```text
http://localhost:5173
```

## 5. Pierwsze użycie aplikacji

1. Prześlij plik PDF.
2. Wybierz dokument w sekcji indeksowania.
3. Kliknij `Indeksuj dokument` albo `Indeksuj wszystkie`.
4. Wybierz zakres wyszukiwania: jeden plik albo całą bazę.
5. Wpisz pytanie po polsku lub angielsku.
6. Sprawdź odpowiedź, numer strony oraz rozwijane fragmenty źródłowe.

## 6. Typowe problemy

### PowerShell blokuje aktywację środowiska

Uruchom jednorazowo w tym terminalu:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Następnie ponownie wykonaj:

```powershell
.venv\Scripts\Activate.ps1
```

### Frontend nie łączy się z backendem

Sprawdź, czy backend działa na porcie `8000` oraz frontend na porcie `5173`.

### Program nie generuje odpowiedzi

Sprawdź, czy plik `backend/.env` zawiera poprawny `GEMINI_API_KEY`. Bez klucza można przesyłać i indeksować dokumenty, ale generowanie odpowiedzi przez model językowy nie zadziała.

### PDF nie daje wyników

Najpierw zaindeksuj dokument. Program odczytuje tekstowy PDF; skany bez warstwy tekstowej wymagają OCR, którego obecna wersja aplikacji nie zawiera.
