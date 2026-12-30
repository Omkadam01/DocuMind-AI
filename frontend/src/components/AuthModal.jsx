import React, { useState } from 'react'
import { X, Loader2, UserCheck, Shield } from 'lucide-react'
import toast from 'react-hot-toast'
import { registerUser, loginUser, createGuestUser, setStoredToken, apiErrorMessage } from '../lib/api'
import { useStore } from '../lib/store'
import BrandLogo from './BrandLogo'

export default function AuthModal({ onAuthenticated }) {
  const { authModalOpen, setAuthModalOpen, setUser, setView } = useStore()
  const [mode, setMode] = useState('login') // login | register
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [busy, setBusy] = useState(false)

  if (!authModalOpen) return null

  const complete = (data) => {
    setStoredToken(data.token)
    setUser(data.user)
    setAuthModalOpen(false)
    setView('workspace')
    onAuthenticated?.(data.user)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const data =
        mode === 'register'
          ? await registerUser({ email, password, display_name: displayName })
          : await loginUser({ email, password })
      complete(data)
      toast.success(mode === 'register' ? 'Workspace account created' : 'Welcome back')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Authentication failed'))
    } finally {
      setBusy(false)
    }
  }

  const handleGuest = async () => {
    setBusy(true)
    try {
      const data = await createGuestUser('Guest Researcher')
      complete(data)
      toast.success('Private guest workspace started')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not start guest workspace'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <div className="w-full max-w-md rounded-2xl border border-atelier-border bg-atelier-elevated shadow-atelier p-6 relative">
        <button
          type="button"
          onClick={() => setAuthModalOpen(false)}
          aria-label="Close sign-in dialog"
          className="absolute right-4 top-4 p-1.5 rounded-lg text-atelier-subtle hover:text-atelier-text hover:bg-atelier-surface"
        >
          <X size={16} />
        </button>

        <div className="mb-5">
          <BrandLogo size={30} subtitle="Private, isolated workspaces" />
          <h2 id="auth-modal-title" className="font-display text-2xl text-atelier-text mt-4">
            {mode === 'login' ? 'Sign in to your workspace' : 'Create your DocuMind account'}
          </h2>
          <p className="text-xs text-atelier-muted mt-1">
            Every workspace is isolated by ownership. Your documents are never shared with other users.
          </p>
        </div>

        <div className="flex p-1 rounded-lg bg-atelier-surface border border-atelier-border mb-4">
          {['login', 'register'].map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`flex-1 py-1.5 text-xs font-medium rounded-md transition-colors ${
                mode === m
                  ? 'bg-atelier-elevated text-atelier-text shadow-atelier-sm'
                  : 'text-atelier-muted hover:text-atelier-text'
              }`}
            >
              {m === 'login' ? 'Sign in' : 'Create account'}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          {mode === 'register' && (
            <div>
              <label className="block text-xs font-medium text-atelier-muted mb-1">Display name</label>
              <input
                type="text"
                required
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Om Kadam"
                className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text focus:border-atelier-accent"
              />
            </div>
          )}
          <div>
            <label className="block text-xs font-medium text-atelier-muted mb-1">Email</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@domain.com"
              className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text focus:border-atelier-accent"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-atelier-muted mb-1">Password</label>
            <input
              type="password"
              required
              minLength={mode === 'register' ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder={mode === 'register' ? 'At least 8 characters' : 'Your password'}
              className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text focus:border-atelier-accent"
            />
          </div>
          <button
            type="submit"
            disabled={busy}
            className="w-full py-2.5 rounded-lg bg-atelier-accent text-atelier-accent-fg text-sm font-semibold hover:bg-atelier-accent-hover transition-colors flex items-center justify-center gap-2 disabled:opacity-60"
          >
            {busy && <Loader2 size={14} className="animate-spin" />}
            {mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <div className="my-4 flex items-center gap-3 text-[11px] text-atelier-subtle">
          <div className="flex-1 h-px bg-atelier-border" />
          <span>or</span>
          <div className="flex-1 h-px bg-atelier-border" />
        </div>

        <button
          type="button"
          onClick={handleGuest}
          disabled={busy}
          className="w-full py-2 rounded-lg border border-atelier-border-strong bg-atelier-surface text-atelier-text text-xs font-medium hover:bg-atelier-bg transition-colors flex items-center justify-center gap-2"
        >
          <UserCheck size={14} className="text-atelier-accent" />
          Continue with an isolated guest workspace
        </button>

        <div className="mt-4 flex items-start gap-2 text-[11px] text-atelier-subtle leading-relaxed">
          <Shield size={13} className="flex-shrink-0 mt-0.5 text-atelier-accent" />
          <span>
            Passwords are hashed with PBKDF2-HMAC-SHA256. Relevant retrieved passages are sent to the configured AI provider (Groq) only when you ask a question.
          </span>
        </div>
      </div>
    </div>
  )
}
