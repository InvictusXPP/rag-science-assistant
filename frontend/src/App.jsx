import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  askQuestion,
  deleteDocument,
  getDocuments,
  getVectorStoreStatus,
  importArxiv,
  indexAllDocuments,
  indexDocument,
  uploadDocument,
} from './api.js'
import './App.css'

function formatBytes(bytes = 0) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function ErrorMessage({ children }) {
  if (!children) return null
  return <div className="notice notice-error" role="alert">{children}</div>
}

function App() {
  const [documents, setDocuments] = useState([])
  const [status, setStatus] = useState({ records_count: 0, collection: 'scientific_publications' })
  const [indexFilename, setIndexFilename] = useState('')
  const [searchFilename, setSearchFilename] = useState('')
  const [fileToUpload, setFileToUpload] = useState(null)
  const [arxivId, setArxivId] = useState('')
  const [question, setQuestion] = useState('')
  const [topK, setTopK] = useState(5)
  const [rewriteQuery, setRewriteQuery] = useState(true)
  const [chunkSize, setChunkSize] = useState(1000)
  const [overlap, setOverlap] = useState(150)
  const [answerResult, setAnswerResult] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState('')

  const refresh = useCallback(async () => {
    try {
      const [documentData, statusData] = await Promise.all([
        getDocuments(),
        getVectorStoreStatus(),
      ])
      const nextDocuments = documentData.documents || []
      setDocuments(nextDocuments)
      setStatus(statusData)
      setIndexFilename((current) => (
        nextDocuments.some((doc) => doc.filename === current) ? current : (nextDocuments[0]?.filename || '')
      ))
      setSearchFilename((current) => (
        current && nextDocuments.some((doc) => doc.filename === current) ? current : ''
      ))
      setError('')
    } catch (err) {
      setError(`Nie udało się połączyć z API. Sprawdź, czy backend działa na porcie 8000. ${err.message}`)
    }
  }, [])

  useEffect(() => {
    refresh()
    const interval = window.setInterval(refresh, 15000)
    return () => window.clearInterval(interval)
  }, [refresh])

  const selectedDocument = useMemo(
    () => documents.find((doc) => doc.filename === indexFilename),
    [documents, indexFilename],
  )

  async function runAction(action, successMessage, callback) {
    setBusy(action)
    setError('')
    setNotice('')
    try {
      const result = await callback()
      setNotice(typeof successMessage === 'function' ? successMessage(result) : successMessage)
      await refresh()
      return result
    } catch (err) {
      setError(err.message || 'Wystąpił nieoczekiwany błąd.')
      return null
    } finally {
      setBusy('')
    }
  }

  async function handleUpload() {
    if (!fileToUpload) {
      setError('Najpierw wybierz plik PDF.')
      return
    }
    const uploaded = await runAction(
      'upload',
      (result) => `Przesłano dokument: ${result.filename}`,
      () => uploadDocument(fileToUpload),
    )
    if (uploaded) {
      setIndexFilename(uploaded.filename)
      setSearchFilename(uploaded.filename)
      setFileToUpload(null)
      const input = document.getElementById('pdf-upload')
      if (input) input.value = ''
    }
  }

  async function handleIndexSelected() {
    if (!indexFilename) {
      setError('Nie ma dokumentu do indeksowania. Prześlij plik PDF.')
      return
    }
    await runAction(
      'index',
      (result) => `Zindeksowano ${result.filename}: ${result.indexed_chunks} fragmentów.`,
      () => indexDocument(indexFilename, chunkSize, overlap),
    )
  }

  async function handleArxivImport(event) {
    event.preventDefault()
    if (!arxivId.trim()) return
    const result = await runAction('arxiv', (item) => `Pobrano dokument: ${item.filename}`, () => importArxiv(arxivId.trim()))
    if (result) {
      setIndexFilename(result.filename)
      setSearchFilename(result.filename)
      setArxivId('')
    }
  }

  async function handleIndexAll() {
    await runAction(
      'index-all',
      (result) => `Indeksowanie zakończone. Sukcesy: ${result.documents_processed}, błędy: ${result.documents_failed}.`,
      () => indexAllDocuments(chunkSize, overlap),
    )
  }

  async function handleAsk(event) {
    event.preventDefault()
    if (!question.trim()) {
      setError('Wpisz pytanie, zanim rozpoczniesz wyszukiwanie.')
      return
    }

    const result = await runAction(
      'ask',
      'Wygenerowano odpowiedź.',
      () => askQuestion({ question: question.trim(), filename: searchFilename, topK, rewriteQuery }),
    )
    if (result) setAnswerResult(result)
  }

  async function handleDelete(filename) {
    const confirmed = window.confirm(`Usunąć dokument „${filename}” oraz jego fragmenty z bazy wektorowej?`)
    if (!confirmed) return
    await runAction(
      'delete',
      `Usunięto dokument: ${filename}`,
      () => deleteDocument(filename),
    )
  }

  return (
    <main className="app-shell">
      <aside className="left-panel">
        <section className="panel upload-panel">
          <div>
            <p className="eyebrow">Biblioteka</p>
            <h2>Prześlij PDF</h2>
            <p className="muted small-copy">Dodaj publikację naukową do swojej bazy.</p>
          </div>
          <div className="upload-control">
            <label className="file-picker" htmlFor="pdf-upload">
              <span className="file-picker-icon">＋</span>
              <span>{fileToUpload ? fileToUpload.name : 'Wybierz plik PDF'}</span>
            </label>
            <input
              id="pdf-upload"
              className="visually-hidden"
              type="file"
              accept="application/pdf,.pdf"
              onChange={(event) => setFileToUpload(event.target.files?.[0] || null)}
            />
            <button className="button button-primary full-width" onClick={handleUpload} disabled={busy !== '' || !fileToUpload}>
              {busy === 'upload' ? 'Przesyłanie…' : 'Prześlij dokument'}
            </button>
          </div>
          <form onSubmit={handleArxivImport} className="upload-control">
            <label htmlFor="arxiv-id">Import z arXiv</label>
            <input id="arxiv-id" value={arxivId} onChange={(event) => setArxivId(event.target.value)} placeholder="np. 2005.11401" />
            <button type="submit" className="button button-secondary full-width" disabled={busy !== '' || !arxivId.trim()}>
              {busy === 'arxiv' ? 'Pobieranie…' : 'Pobierz publikację'}
            </button>
          </form>
        </section>

        <section className="panel index-panel">
          <div>
            <p className="eyebrow">Przetwarzanie</p>
            <h2>Indeksowanie</h2>
            <p className="muted small-copy">Podziel tekst na fragmenty i zapisz embeddingi w bazie wektorowej.</p>
          </div>

          <div className="index-fields">
            <label htmlFor="index-document">Dokument</label>
            <select id="index-document" value={indexFilename} onChange={(event) => setIndexFilename(event.target.value)} disabled={!documents.length}>
              {!documents.length && <option value="">Brak dokumentów</option>}
              {documents.map((doc) => <option key={doc.filename} value={doc.filename}>{doc.filename}</option>)}
            </select>

            <div className="two-fields">
              <div>
                <label htmlFor="chunk-size">Rozmiar fragmentu</label>
                <input id="chunk-size" type="number" min="100" max="5000" step="50" value={chunkSize} onChange={(event) => setChunkSize(Number(event.target.value))} />
              </div>
              <div>
                <label htmlFor="overlap">Overlap</label>
                <input id="overlap" type="number" min="0" max={Math.max(0, chunkSize - 1)} step="10" value={overlap} onChange={(event) => setOverlap(Number(event.target.value))} />
              </div>
            </div>
          </div>

          <div className="index-actions">
            <button className="button button-primary full-width" onClick={handleIndexSelected} disabled={busy !== '' || !documents.length || chunkSize <= overlap || chunkSize < 100}>
              {busy === 'index' ? 'Indeksowanie…' : 'Indeksuj dokument'}
            </button>
            <button className="button button-secondary full-width" onClick={handleIndexAll} disabled={busy !== '' || !documents.length || chunkSize <= overlap || chunkSize < 100}>
              {busy === 'index-all' ? 'Indeksowanie…' : 'Indeksuj wszystkie'}
            </button>
          </div>

          {selectedDocument && (
            <div className="selected-file">
              <span className="status-dot" />
              <span className="selected-file-name" title={selectedDocument.filename}>{selectedDocument.filename}</span>
              <span className="muted tiny">{formatBytes(selectedDocument.size_bytes)}</span>
            </div>
          )}
        </section>
      </aside>

      <section className="center-panel">
        <header className="hero">
          <div className="brand-mark" aria-hidden="true">R</div>
          <p className="eyebrow">Asystent publikacji naukowych</p>
          <h1>Semantyczne przeszukiwanie<span>.</span></h1>
          <p className="hero-subtitle">Zadawaj pytania. Otrzymuj odpowiedzi oparte na źródłach.</p>
        </header>

        <div className="center-workspace">
          <div className="feedback-area">
            <ErrorMessage>{error}</ErrorMessage>
            {notice && !error && <div className="notice notice-success" role="status">{notice}</div>}
          </div>

          {answerResult && (
            <section className="result-panel panel" aria-live="polite">
              <div className="result-heading">
                <div>
                  <p className="eyebrow">Wynik wyszukiwania</p>
                  <h2>Odpowiedź</h2>
                </div>
                <button className="button button-quiet" onClick={() => setAnswerResult(null)}>Wyczyść wynik</button>
              </div>

              <div className="answer-text">{answerResult.answer}</div>

              {answerResult.search_query && (
                <div className="search-query">
                  <span className="detail-label">Zapytanie wyszukiwawcze</span>
                  <p>{answerResult.search_query}</p>
                </div>
              )}

              <div className="citation-section">
                <h3>Cytowania</h3>
                {answerResult.citations?.length ? (
                  <ul className="citation-list">
                    {answerResult.citations.map((citation, index) => (
                      <li key={`${citation.filename}-${citation.chunk_id}-${index}`}>
                        <span className="citation-number">{citation.source_number}</span>
                        <span className="citation-file">{citation.filename}</span>
                        <span className="muted">str. {citation.page_number}</span>
                        <span className="muted citation-chunk">{citation.chunk_id}</span>
                        <span className="distance-value">d = {Number(citation.distance).toFixed(3)}</span>
                      </li>
                    ))}
                  </ul>
                ) : <p className="muted">Nie zwrócono cytowań.</p>}
              </div>

              {answerResult.invalid_citations?.length > 0 && (
                <p role="alert">Uwaga: numery cytowań spoza listy źródeł: {answerResult.invalid_citations.map((number) => `[${number}]`).join(', ')}. Sprawdź odpowiedź w dokumentach.</p>
              )}
              {answerResult.uncited_sentences?.length > 0 && (
                <p role="alert">Uwaga: odpowiedź zawiera zdania bez poprawnego cytowania. Sprawdź je w dokumentach.</p>
              )}

              <div className="source-section">
                <h3>Wyszukane fragmenty źródłowe</h3>
                {answerResult.sources?.length ? answerResult.sources.map((source) => (
                  <details className="source-item" key={`${source.filename}-${source.chunk_id}`}>
                    <summary>
                      <span>Źródło {source.source_number}{answerResult.cited_sources?.some((cited) => cited.source_number === source.source_number) ? ' — cytowane' : ''}</span>
                      <span className="source-title">{source.filename}</span>
                      <span className="muted">str. {source.page_number}</span>
                    </summary>
                    <pre>{source.text}</pre>
                  </details>
                )) : <p className="muted">Brak fragmentów źródłowych.</p>}
              </div>
            </section>
          )}

          {!answerResult && (
            <div className="empty-state">
              <div className="empty-symbol" aria-hidden="true">⌕</div>
              <h2>O czym chcesz przeczytać?</h2>
              <p>Wybierz zakres wyszukiwania i zadaj pytanie dotyczące zaindeksowanych publikacji.</p>
            </div>
          )}

          <form className="question-card" onSubmit={handleAsk}>
            <div className="search-options">
              <label className="rewrite-option" htmlFor="rewrite-query">
                <input id="rewrite-query" type="checkbox" checked={rewriteQuery} onChange={(event) => setRewriteQuery(event.target.checked)} />
                <span>Przeformułuj zapytanie przed wyszukiwaniem</span>
              </label>
            </div>
            <div className="question-controls">
              <div>
                <label htmlFor="search-scope">Zakres wyszukiwania</label>
                <select id="search-scope" value={searchFilename} onChange={(event) => setSearchFilename(event.target.value)}>
                  <option value="">Cała baza dokumentów</option>
                  {documents.map((doc) => <option key={doc.filename} value={doc.filename}>{doc.filename}</option>)}
                </select>
              </div>
              <div>
                <label htmlFor="top-k">Maks. liczba fragmentów</label>
                <select id="top-k" value={topK} onChange={(event) => setTopK(Number(event.target.value))}>
                  {[3, 5, 7, 10, 12, 15].map((value) => <option key={value} value={value}>{value}</option>)}
                </select>
              </div>
            </div>
            <div className="question-row">
              <textarea
                id="question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="Zadaj pytanie dotyczące publikacji naukowych…"
                rows={3}
                maxLength={4000}
                aria-label="Treść pytania"
              />
              <button className="ask-button" type="submit" disabled={busy !== '' || !question.trim()} aria-label="Zadaj pytanie">
                {busy === 'ask' ? <span className="loading-spinner" /> : <span aria-hidden="true">↗</span>}
              </button>
            </div>
            <div className="question-footer">
              <span className="muted tiny">Odpowiedzi generowane na podstawie odnalezionych fragmentów.</span>
              <span className="muted tiny">{question.length}/4000</span>
            </div>
          </form>
        </div>
      </section>

      <aside className="right-panel">
        <section className="panel documents-panel">
          <div className="documents-heading">
            <div>
              <p className="eyebrow">Zasoby</p>
              <h2>Baza dokumentów</h2>
            </div>
            <button className="icon-button" onClick={refresh} title="Odśwież listę" aria-label="Odśwież listę">↻</button>
          </div>

          <div className="stats-grid">
            <div className="stat-card">
              <span className="stat-value">{documents.length}</span>
              <span className="stat-label">Dokumenty</span>
            </div>
            <div className="stat-card">
              <span className="stat-value">{status.records_count ?? 0}</span>
              <span className="stat-label">Fragmenty</span>
            </div>
          </div>

          <div className="list-heading">
            <span>Pliki PDF</span>
            <span className="muted tiny">{documents.length}</span>
          </div>

          <div className="document-list">
            {!documents.length && (
              <div className="empty-documents">
                <span className="empty-document-icon">▤</span>
                <p>Brak dokumentów</p>
                <span className="muted tiny">Prześlij pierwszy plik PDF.</span>
              </div>
            )}
            {documents.map((doc) => (
              <article className={`document-item ${searchFilename === doc.filename ? 'document-item-active' : ''}`} key={doc.filename}>
                <button className="document-select" onClick={() => setSearchFilename(doc.filename)} title={`Szukaj w: ${doc.filename}`}>
                  <span className="pdf-icon">PDF</span>
                  <span className="document-copy">
                    <strong>{doc.filename}</strong>
                    <span>{formatBytes(doc.size_bytes)}</span>
                  </span>
                </button>
                <button className="document-delete" onClick={() => handleDelete(doc.filename)} disabled={busy !== ''} title={`Usuń ${doc.filename}`} aria-label={`Usuń ${doc.filename}`}>×</button>
              </article>
            ))}
          </div>

          <div className="database-footer">
            <span className="status-dot" />
            <span className="muted tiny">Baza wektorowa</span>
            <strong>{status.collection || 'scientific_publications'}</strong>
          </div>
        </section>
      </aside>
    </main>
  )
}

export default App
