const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options)
  const contentType = response.headers.get('content-type') || ''
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    const detail = typeof payload === 'object'
      ? payload.detail || payload.error || JSON.stringify(payload)
      : payload
    throw new Error(detail || `Błąd HTTP ${response.status}`)
  }

  return payload
}

export function getDocuments() {
  return request('/documents')
}

export function getVectorStoreStatus() {
  return request('/vector-store/status')
}

export function uploadDocument(file) {
  const body = new FormData()
  body.append('file', file)
  return request('/documents/upload', { method: 'POST', body })
}

export function importArxiv(identifier) {
  return request('/documents/import-arxiv', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identifier }),
  })
}

export function indexDocument(filename, chunkSize, overlap) {
  const params = new URLSearchParams({
    chunk_size: String(chunkSize),
    overlap: String(overlap),
  })
  return request(`/documents/${encodeURIComponent(filename)}/index?${params}`, {
    method: 'POST',
  })
}

export function indexAllDocuments(chunkSize, overlap) {
  const params = new URLSearchParams({
    chunk_size: String(chunkSize),
    overlap: String(overlap),
  })
  return request(`/documents/index-all?${params}`, { method: 'POST' })
}

export function deleteDocument(filename) {
  return request(`/documents/${encodeURIComponent(filename)}`, { method: 'DELETE' })
}

export function askQuestion({ question, filename, topK, rewriteQuery }) {
  return request('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      top_k: topK,
      filename: filename || null,
      rewrite_query: rewriteQuery,
    }),
  })
}
