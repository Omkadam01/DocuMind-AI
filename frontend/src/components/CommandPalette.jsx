import React, { useEffect, useState } from 'react'
import {
  Search, MessageSquare, FileText, FlaskConical, GraduationCap,
  FolderArchive, Settings, Plus, Moon, Sun, Maximize2,
} from 'lucide-react'
import { useStore } from '../lib/store'

export default function CommandPalette({ onNewSession }) {
  const {
    commandOpen, setCommandOpen, setActivePanel, setTheme, theme,
    focusMode, setFocusMode,
  } = useStore()
  const [query, setQuery] = useState('')

  useEffect(() => {
    const onKey = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setCommandOpen(!commandOpen)
      } else if (e.key === 'Escape' && commandOpen) {
        setCommandOpen(false)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [commandOpen, setCommandOpen])

  if (!commandOpen) return null

  const actions = [
    { id: 'new', label: 'New conversation workspace', icon: Plus, run: () => onNewSession?.() },
    { id: 'chat', label: 'Go to Chat workspace', icon: MessageSquare, run: () => setActivePanel('chat') },
    { id: 'library', label: 'Open Document Library', icon: FileText, run: () => setActivePanel('library') },
    { id: 'research', label: 'Open Research Studio', icon: FlaskConical, run: () => setActivePanel('research') },
    { id: 'study', label: 'Open Study Studio', icon: GraduationCap, run: () => setActivePanel('study') },
    { id: 'artifacts', label: 'Open Artifacts & Exports', icon: FolderArchive, run: () => setActivePanel('artifacts') },
    { id: 'settings', label: 'Open Settings & Diagnostics', icon: Settings, run: () => setActivePanel('settings') },
    { id: 'focus', label: focusMode ? 'Exit focus mode' : 'Enter focus mode', icon: Maximize2, run: () => setFocusMode(!focusMode) },
    {
      id: 'theme',
      label: `Switch to ${theme === 'dark' ? 'Light' : 'Dark'} theme`,
      icon: theme === 'dark' ? Sun : Moon,
      run: () => setTheme(theme === 'dark' ? 'light' : 'dark'),
    },
  ].filter((a) => a.label.toLowerCase().includes(query.toLowerCase()))

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-[14vh] bg-black/45 backdrop-blur-sm p-4"
      onClick={() => setCommandOpen(false)}
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
    >
      <div
        className="w-full max-w-lg rounded-2xl border border-atelier-border bg-atelier-elevated shadow-atelier overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 px-4 py-3 border-b border-atelier-border">
          <Search size={16} className="text-atelier-subtle" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Jump to a studio, action, or theme…"
            className="flex-1 bg-transparent text-sm text-atelier-text placeholder-atelier-subtle outline-none"
          />
          <kbd className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-atelier-surface border border-atelier-border text-atelier-subtle">
            ESC
          </kbd>
        </div>
        <div className="max-h-72 overflow-y-auto p-2">
          {actions.length === 0 ? (
            <div className="py-8 text-center text-xs text-atelier-subtle">No matching commands</div>
          ) : (
            actions.map((a) => (
              <button
                key={a.id}
                type="button"
                onClick={() => {
                  a.run()
                  setCommandOpen(false)
                  setQuery('')
                }}
                className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-atelier-text hover:bg-atelier-surface transition-colors text-left"
              >
                <a.icon size={15} className="text-atelier-accent" />
                <span>{a.label}</span>
              </button>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
