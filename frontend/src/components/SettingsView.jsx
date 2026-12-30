import React, { useEffect, useState } from 'react'
import { Settings, Sun, Moon, Monitor, Activity, Shield, Keyboard, LogOut } from 'lucide-react'
import { healthCheck, logoutUser, setStoredToken } from '../lib/api'
import { useStore } from '../lib/store'

export default function SettingsView() {
  const {
    theme, setTheme, models, selectedModel, setSelectedModel,
    topK, setTopK, user, setUser, setView, setActiveSession,
    setSessions, setMessages, setDocuments, setArtifacts,
  } = useStore()
  const [diag, setDiag] = useState(null)

  useEffect(() => {
    healthCheck().then(setDiag).catch(() => setDiag({ status: 'unreachable' }))
  }, [])

  const handleLogout = async () => {
    try {
      await logoutUser()
    } catch {
      // ignore
    }
    setStoredToken(null)
    setUser(null)
    setSessions([])
    setActiveSession(null)
    setMessages([])
    setDocuments([])
    setArtifacts([])
    setView('landing')
  }

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 max-w-4xl w-full mx-auto space-y-6">
      <div>
        <div className="flex items-center gap-2 text-atelier-accent text-xs font-semibold uppercase tracking-wider mb-1">
          <Settings size={14} /> Settings & Diagnostics
        </div>
        <h1 className="font-display text-3xl text-atelier-text">Workspace preferences</h1>
      </div>

      {/* Appearance */}
      <section className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-3">
        <h2 className="text-sm font-semibold text-atelier-text">Appearance</h2>
        <div className="grid grid-cols-3 gap-2.5">
          {[
            { id: 'light', label: 'Light', icon: Sun },
            { id: 'dark', label: 'Dark', icon: Moon },
            { id: 'system', label: 'System', icon: Monitor },
          ].map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => setTheme(opt.id)}
              className={`flex items-center justify-center gap-2 py-2.5 rounded-xl border text-xs font-medium transition-colors ${
                theme === opt.id
                  ? 'border-atelier-accent bg-atelier-accent-soft text-atelier-accent'
                  : 'border-atelier-border bg-atelier-bg text-atelier-muted hover:text-atelier-text'
              }`}
            >
              <opt.icon size={14} /> {opt.label}
            </button>
          ))}
        </div>
      </section>

      {/* Models & Retrieval */}
      <section className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-4">
        <h2 className="text-sm font-semibold text-atelier-text">Model & Retrieval</h2>
        <div>
          <label className="block text-xs text-atelier-muted mb-1.5">Active Groq model</label>
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          >
            {(models.length
              ? models
              : [
                  { id: 'llama-3.3-70b-versatile', label: 'LLaMA 3.3 70B Versatile' },
                  { id: 'llama-3.1-8b-instant', label: 'LLaMA 3.1 8B Instant' },
                  { id: 'mixtral-8x7b-32768', label: 'Mixtral 8x7B' },
                ]
            ).map((m) => (
              <option key={m.id} value={m.id}>
                {m.label} ({m.provider || 'Groq'})
              </option>
            ))}
          </select>
        </div>
        <div>
          <div className="flex items-center justify-between text-xs text-atelier-muted mb-1">
            <span>Passages retrieved per question (top-K)</span>
            <span className="font-mono font-semibold text-atelier-accent">{topK}</span>
          </div>
          <input
            type="range"
            min={3}
            max={16}
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value))}
            className="w-full accent-teal-600"
          />
        </div>
      </section>

      {/* Diagnostics */}
      <section className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-3">
        <h2 className="text-sm font-semibold text-atelier-text flex items-center gap-2">
          <Activity size={14} className="text-atelier-accent" /> System Diagnostics
        </h2>
        <div className="grid sm:grid-cols-2 gap-2.5 text-xs font-mono">
          <div className="p-3 rounded-lg bg-atelier-bg border border-atelier-border">
            <div className="text-atelier-subtle text-[10px]">API Status</div>
            <div className="text-atelier-text mt-0.5">{diag?.status || 'checking…'}</div>
          </div>
          <div className="p-3 rounded-lg bg-atelier-bg border border-atelier-border">
            <div className="text-atelier-subtle text-[10px]">Backend Version</div>
            <div className="text-atelier-text mt-0.5">{diag?.version || '—'}</div>
          </div>
          <div className="p-3 rounded-lg bg-atelier-bg border border-atelier-border">
            <div className="text-atelier-subtle text-[10px]">Retrieval Engine</div>
            <div className="text-atelier-text mt-0.5 truncate">{diag?.retrieval_backend || '—'}</div>
          </div>
          <div className="p-3 rounded-lg bg-atelier-bg border border-atelier-border">
            <div className="text-atelier-subtle text-[10px]">Live LLM Configured</div>
            <div className="text-atelier-text mt-0.5">
              {diag ? (diag.llm_configured ? 'Yes (Groq)' : 'Missing GROQ_API_KEY') : '—'}
            </div>
          </div>
        </div>
      </section>

      {/* Keyboard Shortcuts */}
      <section className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-2.5">
        <h2 className="text-sm font-semibold text-atelier-text flex items-center gap-2">
          <Keyboard size={14} className="text-atelier-accent" /> Keyboard Shortcuts
        </h2>
        <div className="grid sm:grid-cols-2 gap-2 text-xs text-atelier-muted">
          <div className="flex justify-between"><span>Command Palette</span><kbd className="font-mono px-1.5 py-0.5 rounded bg-atelier-surface border border-atelier-border">Ctrl / ⌘ K</kbd></div>
          <div className="flex justify-between"><span>Send message</span><kbd className="font-mono px-1.5 py-0.5 rounded bg-atelier-surface border border-atelier-border">Enter</kbd></div>
          <div className="flex justify-between"><span>New line in composer</span><kbd className="font-mono px-1.5 py-0.5 rounded bg-atelier-surface border border-atelier-border">Shift + Enter</kbd></div>
          <div className="flex justify-between"><span>Close dialog</span><kbd className="font-mono px-1.5 py-0.5 rounded bg-atelier-surface border border-atelier-border">Esc</kbd></div>
        </div>
      </section>

      {/* Privacy & Account */}
      <section className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-3">
        <h2 className="text-sm font-semibold text-atelier-text flex items-center gap-2">
          <Shield size={14} className="text-atelier-accent" /> Account & Privacy
        </h2>
        <p className="text-xs text-atelier-muted leading-relaxed">
          Signed in as <strong className="text-atelier-text">{user?.display_name || 'Guest'}</strong>
          {user?.email ? ` (${user.email})` : ` (${user?.role || 'guest'} workspace)`}. Uploaded files are stored in the server&apos;s persistent data directory scoped to your account ID. Relevant retrieved passages are transmitted to Groq only when you submit a query or studio task.
        </p>
        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-lg border border-atelier-border text-xs font-medium text-atelier-danger hover:bg-atelier-surface"
        >
          <LogOut size={13} /> Sign out & return to landing page
        </button>
      </section>
    </div>
  )
}
