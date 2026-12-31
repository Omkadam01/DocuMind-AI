import React, { useState } from 'react'
import {
  Plus, MessageSquare, FileText, FlaskConical, GraduationCap,
  FolderArchive, Settings, Search, Pin, Archive, Trash2, Edit3,
  Sun, Moon, Command, PanelLeftClose,
} from 'lucide-react'
import toast from 'react-hot-toast'
import BrandLogo from './BrandLogo'
import { useStore } from '../lib/store'
import {
  deleteSession, updateSession, renameSession, listSessions,
  getMessages, getDocuments, listArtifacts, apiErrorMessage,
} from '../lib/api'

const NAV_ITEMS = [
  { id: 'chat', label: 'Chat', icon: MessageSquare },
  { id: 'library', label: 'Library', icon: FileText },
  { id: 'research', label: 'Research Studio', icon: FlaskConical },
  { id: 'study', label: 'Study Studio', icon: GraduationCap },
  { id: 'artifacts', label: 'Artifacts', icon: FolderArchive },
  { id: 'settings', label: 'Settings', icon: Settings },
]

export default function Sidebar({ onNewSession, onSelectSession }) {
  const {
    sessions, setSessions, activeSession, setActiveSession,
    setMessages, setDocuments, setArtifacts, documents,
    activePanel, setActivePanel, setSidebarOpen,
    theme, setTheme, setCommandOpen, user,
  } = useStore()

  const [search, setSearch] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editName, setEditName] = useState('')

  const loadSession = async (sess) => {
    const sid = sess.id || sess.session_id
    setActiveSession({ ...sess, id: sid, session_id: sid })
    setActivePanel('chat')
    onSelectSession?.()
    try {
      const [msgs, docs, arts] = await Promise.all([
        getMessages(sid),
        getDocuments(sid),
        listArtifacts(sid),
      ])
      setMessages(msgs)
      setDocuments(docs)
      setArtifacts(arts)
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not load session'))
    }
  }

  const refreshSessions = async () => {
    const data = await listSessions()
    setSessions(data)
  }

  const handleRename = async (id) => {
    if (!editName.trim()) return setEditingId(null)
    try {
      await renameSession(id, editName.trim())
      await refreshSessions()
      if (activeSession?.id === id) {
        setActiveSession({ ...activeSession, name: editName.trim() })
      }
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Rename failed'))
    } finally {
      setEditingId(null)
    }
  }

  const handlePin = async (e, sess) => {
    e.stopPropagation()
    try {
      await updateSession(sess.id, { pinned: !sess.pinned })
      await refreshSessions()
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not pin session'))
    }
  }

  const handleArchive = async (e, sess) => {
    e.stopPropagation()
    try {
      await updateSession(sess.id, { archived: true })
      await refreshSessions()
      if (activeSession?.id === sess.id) {
        setActiveSession(null)
        setMessages([])
        setDocuments([])
        setArtifacts([])
      }
      toast.success('Workspace archived')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Archive failed'))
    }
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    try {
      await deleteSession(id)
      await refreshSessions()
      if (activeSession?.id === id) {
        setActiveSession(null)
        setMessages([])
        setDocuments([])
        setArtifacts([])
      }
      toast.success('Workspace deleted')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Delete failed'))
    }
  }

  const filteredSessions = sessions.filter((s) =>
    (s.name || '').toLowerCase().includes(search.toLowerCase())
  )

  return (
    <aside
      className="w-72 h-full flex flex-col border-r border-atelier-border bg-atelier-surface flex-shrink-0"
      aria-label="Workspace navigation"
    >
      {/* Header */}
      <div className="px-4 h-16 flex items-center justify-between border-b border-atelier-border">
        <BrandLogo size={26} subtitle="v3.0 Atelier" />
        <button
          type="button"
          onClick={() => setSidebarOpen(false)}
          aria-label="Collapse sidebar"
          className="p-1.5 rounded-lg text-atelier-subtle hover:text-atelier-text hover:bg-atelier-bg"
        >
          <PanelLeftClose size={16} />
        </button>
      </div>

      {/* Primary action */}
      <div className="p-3 space-y-2">
        <button
          type="button"
          onClick={onNewSession}
          className="w-full flex items-center justify-center gap-2 py-2 rounded-lg bg-atelier-accent text-atelier-accent-fg text-xs font-semibold hover:bg-atelier-accent-hover transition-colors"
        >
          <Plus size={14} /> New workspace
        </button>
        <button
          type="button"
          onClick={() => setCommandOpen(true)}
          className="w-full flex items-center justify-between px-3 py-1.5 rounded-lg border border-atelier-border bg-atelier-bg text-[11px] text-atelier-subtle hover:text-atelier-text transition-colors"
        >
          <span className="inline-flex items-center gap-1.5">
            <Command size={12} /> Command palette
          </span>
          <kbd className="font-mono text-[10px]">⌘K</kbd>
        </button>
      </div>

      {/* Studio Nav */}
      <nav className="px-2.5 pb-2 space-y-0.5 border-b border-atelier-border" aria-label="Studios">
        {NAV_ITEMS.map((item) => {
          const active = activePanel === item.id
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => setActivePanel(item.id)}
              className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-xs font-medium transition-colors ${
                active
                  ? 'bg-atelier-accent-soft text-atelier-accent'
                  : 'text-atelier-muted hover:text-atelier-text hover:bg-atelier-bg'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <item.icon size={15} />
                {item.label}
              </span>
              {item.id === 'library' && documents.length > 0 && (
                <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-atelier-elevated border border-atelier-border text-atelier-muted">
                  {documents.length}
                </span>
              )}
            </button>
          )
        })}
      </nav>

      {/* Session history */}
      <div className="flex-1 flex flex-col min-h-0 px-2.5 pt-3">
        <div className="px-1 pb-2 flex items-center justify-between">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-atelier-subtle">
            Conversations
          </span>
          <span className="font-mono text-[10px] text-atelier-subtle">{sessions.length}</span>
        </div>
        <div className="relative mb-2 px-0.5">
          <Search size={12} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-atelier-subtle" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter history…"
            className="w-full pl-7 pr-2 py-1.5 rounded-md border border-atelier-border bg-atelier-bg text-[11px] text-atelier-text"
          />
        </div>
        <div className="flex-1 overflow-y-auto space-y-0.5 pb-2">
          {filteredSessions.length === 0 ? (
            <div className="py-8 text-center text-[11px] text-atelier-subtle">
              No workspaces yet
            </div>
          ) : (
            filteredSessions.map((sess) => {
              const isActive = activeSession?.id === sess.id
              const isEditing = editingId === sess.id
              return (
                <div
                  key={sess.id}
                  onClick={() => !isEditing && loadSession(sess)}
                  className={`group flex items-center gap-2 px-2.5 py-2 rounded-lg cursor-pointer transition-colors ${
                    isActive
                      ? 'bg-atelier-elevated border border-atelier-border-strong shadow-atelier-sm'
                      : 'border border-transparent hover:bg-atelier-bg'
                  }`}
                >
                  <div className="min-w-0 flex-1">
                    {isEditing ? (
                      <input
                        autoFocus
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') handleRename(sess.id)
                          if (e.key === 'Escape') setEditingId(null)
                        }}
                        onBlur={() => handleRename(sess.id)}
                        onClick={(e) => e.stopPropagation()}
                        className="w-full bg-transparent text-xs text-atelier-text border-b border-atelier-accent outline-none"
                      />
                    ) : (
                      <>
                        <div className="flex items-center gap-1.5">
                          {sess.pinned && <Pin size={10} className="text-atelier-accent flex-shrink-0" />}
                          <span className="text-xs font-medium text-atelier-text truncate">{sess.name}</span>
                        </div>
                        <div className="text-[10px] text-atelier-subtle mt-0.5 font-mono">
                          {sess.document_count || 0} docs · {sess.message_count || 0} msgs
                        </div>
                      </>
                    )}
                  </div>
                  <div className="hidden group-hover:flex items-center gap-0.5">
                    <button
                      type="button"
                      title={sess.pinned ? 'Unpin' : 'Pin'}
                      onClick={(e) => handlePin(e, sess)}
                      className="p-1 rounded text-atelier-subtle hover:text-atelier-accent"
                    >
                      <Pin size={11} />
                    </button>
                    <button
                      type="button"
                      title="Rename"
                      onClick={(e) => {
                        e.stopPropagation()
                        setEditingId(sess.id)
                        setEditName(sess.name)
                      }}
                      className="p-1 rounded text-atelier-subtle hover:text-atelier-text"
                    >
                      <Edit3 size={11} />
                    </button>
                    <button
                      type="button"
                      title="Archive"
                      onClick={(e) => handleArchive(e, sess)}
                      className="p-1 rounded text-atelier-subtle hover:text-atelier-text"
                    >
                      <Archive size={11} />
                    </button>
                    <button
                      type="button"
                      title="Delete"
                      onClick={(e) => handleDelete(e, sess.id)}
                      className="p-1 rounded text-atelier-subtle hover:text-atelier-danger"
                    >
                      <Trash2 size={11} />
                    </button>
                  </div>
                </div>
              )
            })
          )}
        </div>
      </div>

      {/* Footer */}
      <div className="px-3.5 py-3 border-t border-atelier-border flex items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="text-xs font-medium text-atelier-text truncate">
            {user?.display_name || 'Guest Researcher'}
          </div>
          <div className="text-[10px] text-atelier-subtle uppercase font-mono">
            {user?.role || 'guest'} workspace
          </div>
        </div>
        <button
          type="button"
          onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
          aria-label="Toggle light/dark theme"
          className="p-1.5 rounded-lg border border-atelier-border bg-atelier-bg text-atelier-muted hover:text-atelier-text"
        >
          {theme === 'dark' ? <Sun size={14} /> : <Moon size={14} />}
        </button>
      </div>
    </aside>
  )
}
