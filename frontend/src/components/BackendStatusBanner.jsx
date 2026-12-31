import React, { useEffect, useState, useCallback, useRef } from 'react'
import { Loader2, RefreshCw, AlertCircle, Info } from 'lucide-react'
import { healthCheck } from '../lib/api'

/**
 * Probes /health and gracefully handles Render Free cold starts (30-50s spin-up)
 * with automatic backoff retries and a manual Retry button.
 */
export default function BackendStatusBanner({ onStatus }) {
  const [state, setState] = useState('checking') // checking | waking | ready | offline
  const [attempt, setAttempt] = useState(0)
  const [info, setInfo] = useState(null)
  const timerRef = useRef(null)

  const probe = useCallback(async (currentAttempt = 1) => {
    setAttempt(currentAttempt)
    setState(currentAttempt > 1 ? 'waking' : 'checking')
    try {
      const data = await healthCheck()
      setInfo(data)
      setState('ready')
      onStatus?.({ ready: true, data })
    } catch {
      if (currentAttempt < 4) {
        setState('waking')
        const delayMs = Math.min(12000, 3000 * currentAttempt)
        timerRef.current = setTimeout(() => probe(currentAttempt + 1), delayMs)
      } else {
        setState('offline')
        onStatus?.({ ready: false, data: null })
      }
    }
  }, [onStatus])

  useEffect(() => {
    probe(1)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [probe])

  if (state === 'checking') return null

  if (state === 'waking') {
    return (
      <div
        role="status"
        aria-live="polite"
        className="w-full px-4 py-2 border-b border-atelier-border bg-atelier-accent-soft text-atelier-accent text-xs flex flex-wrap items-center justify-center gap-2"
      >
        <Loader2 size={13} className="animate-spin flex-shrink-0" />
        <span>
          <strong>Waking up the backend service</strong> (free-tier cold start can take ~30–50s · retry {attempt}/4)…
        </span>
      </div>
    )
  }

  if (state === 'offline') {
    return (
      <div
        role="alert"
        className="w-full px-4 py-2 border-b border-atelier-border bg-atelier-amber-soft text-atelier-amber text-xs flex flex-wrap items-center justify-center gap-3"
      >
        <span className="inline-flex items-center gap-1.5">
          <AlertCircle size={13} className="flex-shrink-0" />
          Backend API is currently unavailable or still starting up.
        </span>
        <button
          type="button"
          onClick={() => probe(1)}
          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-current/30 font-medium hover:opacity-80"
        >
          <RefreshCw size={11} /> Retry connection
        </button>
      </div>
    )
  }

  // When live and using ephemeral demo storage, display an honest minimal disclosure
  if (state === 'ready' && info?.storage_mode === 'ephemeral') {
    return (
      <div className="w-full px-4 py-1.5 border-b border-atelier-border bg-atelier-surface text-atelier-muted text-[11px] flex items-center justify-center gap-1.5">
        <Info size={12} className="text-atelier-accent flex-shrink-0" />
        <span>
          Temporary demo deployment — uploaded documents and conversations may reset after server restarts.
        </span>
      </div>
    )
  }

  return null
}
