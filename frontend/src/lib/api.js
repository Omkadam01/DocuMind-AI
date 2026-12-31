import axios from 'axios'

const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/+$/, '')
const TOKEN_KEY = 'documind_auth_token'

export const getStoredToken = () => {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export const setStoredToken = (token) => {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore storage errors
  }
}

const http = axios.create({ baseURL: BASE, timeout: 120000 })

http.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) {
    config.headers = config.headers || {}
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const getApiBase = () => BASE

export const apiErrorMessage = (err, fallback = 'Request failed') =>
  err?.response?.data?.detail || err?.message || fallback

// ── Health & Models ──────────────────────────────────────────────────────────
export const healthCheck = () => http.get('/health').then((r) => r.data)
export const readinessCheck = () => http.get('/ready').then((r) => r.data)
export const fetchModels = () => http.get('/models').then((r) => r.data)

// ── Auth & Workspaces ────────────────────────────────────────────────────────
export const registerUser = (payload) => http.post('/auth/register', payload).then((r) => r.data)
export const loginUser = (payload) => http.post('/auth/login', payload).then((r) => r.data)
export const createGuestUser = (display_name = 'Guest Researcher') =>
  http.post('/auth/guest', { display_name }).then((r) => r.data)
export const createDemoWorkspace = () => http.post('/auth/demo').then((r) => r.data)
export const fetchMe = () => http.get('/auth/me').then((r) => r.data)
export const logoutUser = () => http.post('/auth/logout').then((r) => r.data)

// ── Sessions ─────────────────────────────────────────────────────────────────
export const createSession = (payload) =>
  http.post('/sessions/create', typeof payload === 'string' ? { name: payload } : payload).then((r) => r.data)
export const listSessions = (includeArchived = false) =>
  http.get(`/sessions?include_archived=${includeArchived}`).then((r) => r.data)
export const updateSession = (id, payload) => http.patch(`/sessions/${id}`, payload).then((r) => r.data)
export const renameSession = (id, name) => http.patch(`/sessions/${id}/rename`, { name }).then((r) => r.data)
export const deleteSession = (id) => http.delete(`/sessions/${id}`).then((r) => r.data)
export const getMessages = (id) => http.get(`/sessions/${id}/messages`).then((r) => r.data)

// ── Documents (Real XHR Progress) ────────────────────────────────────────────
export const getDocuments = (id) => http.get(`/sessions/${id}/documents`).then((r) => r.data)
export const uploadDocs = (sessionId, files, onProgress) => {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  return http
    .post(`/sessions/${sessionId}/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total))
        }
      },
    })
    .then((r) => r.data)
}
export const updateDocument = (docId, payload) => http.patch(`/documents/${docId}`, payload).then((r) => r.data)
export const deleteDocument = (docId) => http.delete(`/documents/${docId}`).then((r) => r.data)
export const reindexDocument = (docId) => http.post(`/documents/${docId}/reindex`).then((r) => r.data)
export const getDocumentPages = (docId) => http.get(`/documents/${docId}/pages`).then((r) => r.data)
export const fetchDocumentBlobUrl = async (docId) => {
  const res = await http.get(`/documents/${docId}/file`, { responseType: 'blob' })
  return URL.createObjectURL(res.data)
}

// ── True SSE Streaming QA ────────────────────────────────────────────────────
export async function streamAskQuestion(payload, { onStatus, onCitations, onToken, onDone, onError, signal }) {
  const token = getStoredToken()
  const res = await fetch(`${BASE}/ask/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  })

  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) detail = data.detail
    } catch {
      // ignore parse error
    }
    throw new Error(detail)
  }

  const reader = res.body?.getReader()
  if (!reader) throw new Error('Streaming is not supported by this browser.')

  const decoder = new TextDecoder()
  let buffer = ''
  let terminalEvent = false

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })

    const chunks = buffer.split('\n\n')
    buffer = chunks.pop() || ''

    for (const rawBlock of chunks) {
      let eventName = 'message'
      const dataLines = []
      for (const line of rawBlock.split('\n')) {
        if (line.startsWith('event:')) eventName = line.slice(6).trim()
        else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim())
      }
      if (!dataLines.length) continue
      let parsed = {}
      try {
        parsed = JSON.parse(dataLines.join('\n'))
      } catch {
        continue
      }
      if (eventName === 'status') onStatus?.(parsed)
      else if (eventName === 'citations') onCitations?.(parsed)
      else if (eventName === 'token') onToken?.(parsed.text || '')
      else if (eventName === 'done') {
        terminalEvent = true
        onDone?.(parsed)
      } else if (eventName === 'error') {
        terminalEvent = true
        onError?.(parsed.detail || 'Streaming error')
      }
    }
  }
  if (!terminalEvent) throw new Error('The connection closed before the answer finished. Please retry.')
}

// ── Research & Study Studios ─────────────────────────────────────────────────
export const runResearchTask = (payload) => http.post('/research/run', payload).then((r) => r.data)
export const generateStudyMaterial = (payload) => http.post('/study/generate', payload).then((r) => r.data)

// ── Artifacts & Real Exports ─────────────────────────────────────────────────
export const listArtifacts = (sessionId) => http.get(`/sessions/${sessionId}/artifacts`).then((r) => r.data)
export const createArtifact = (payload) => http.post('/artifacts', payload).then((r) => r.data)
export const updateArtifact = (id, payload) => http.patch(`/artifacts/${id}`, payload).then((r) => r.data)
export const deleteArtifact = (id) => http.delete(`/artifacts/${id}`).then((r) => r.data)
export const downloadArtifactExport = async (artifactId, format, fallbackTitle = 'documind_report') => {
  const res = await http.get(`/artifacts/${artifactId}/export?format=${encodeURIComponent(format)}`, {
    responseType: 'blob',
  })
  const url = URL.createObjectURL(res.data)
  const a = document.createElement('a')
  a.href = url
  a.download = `${fallbackTitle.replace(/[^A-Za-z0-9_-]+/g, '_')}.${format}`
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
