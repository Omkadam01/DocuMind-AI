import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { FolderArchive, Download, Trash2, Edit3, Check, X } from 'lucide-react'
import toast from 'react-hot-toast'
import {
  downloadArtifactExport, deleteArtifact, updateArtifact,
  listArtifacts, apiErrorMessage,
} from '../lib/api'
import { useStore } from '../lib/store'

export default function ArtifactsView() {
  const { activeSession, artifacts, setArtifacts } = useStore()
  const [selectedId, setSelectedId] = useState(null)
  const [editing, setEditing] = useState(false)
  const [draftTitle, setDraftTitle] = useState('')
  const [draftContent, setDraftContent] = useState('')

  const active = artifacts.find((a) => a.id === selectedId) || artifacts[0] || null

  const refresh = async () => {
    if (!activeSession) return
    const list = await listArtifacts(activeSession.id)
    setArtifacts(list)
  }

  const startEdit = (art) => {
    setDraftTitle(art.title)
    setDraftContent(art.content)
    setEditing(true)
  }

  const saveEdit = async () => {
    if (!active) return
    try {
      await updateArtifact(active.id, { title: draftTitle, content: draftContent })
      await refresh()
      setEditing(false)
      toast.success('Artifact updated')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Save failed'))
    }
  }

  const handleDelete = async (art) => {
    try {
      await deleteArtifact(art.id)
      await refresh()
      if (selectedId === art.id) setSelectedId(null)
      toast.success('Artifact deleted')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Delete failed'))
    }
  }

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 max-w-6xl w-full mx-auto space-y-5">
      <div>
        <div className="flex items-center gap-2 text-atelier-accent text-xs font-semibold uppercase tracking-wider mb-1">
          <FolderArchive size={14} /> Artifacts & Exports
        </div>
        <h1 className="font-display text-3xl text-atelier-text">Saved reports, notes & structured outputs</h1>
        <p className="text-sm text-atelier-muted mt-1">
          Edit any generated artifact and export to Markdown, plain text, CSV, PDF, or Word (.docx) with citations preserved.
        </p>
      </div>

      {!artifacts.length ? (
        <div className="rounded-2xl border border-atelier-border bg-atelier-surface/50 py-16 text-center">
          <FolderArchive size={28} className="mx-auto text-atelier-subtle mb-2" />
          <p className="text-sm font-medium text-atelier-text">No artifacts saved yet</p>
          <p className="text-xs text-atelier-muted mt-1">
            Save any chat answer, or run an analysis in Research Studio / Study Studio.
          </p>
        </div>
      ) : (
        <div className="grid lg:grid-cols-12 gap-4">
          <div className="lg:col-span-4 space-y-2">
            {artifacts.map((art) => (
              <button
                key={art.id}
                type="button"
                onClick={() => {
                  setSelectedId(art.id)
                  setEditing(false)
                }}
                className={`w-full text-left p-3.5 rounded-xl border transition-colors ${
                  active?.id === art.id
                    ? 'border-atelier-accent bg-atelier-accent-soft'
                    : 'border-atelier-border bg-atelier-elevated hover:border-atelier-border-strong'
                }`}
              >
                <div className="text-xs font-semibold text-atelier-text truncate">{art.title}</div>
                <div className="text-[10px] font-mono text-atelier-subtle mt-1 uppercase">
                  {art.artifact_type} · {(art.citations || []).length} citations
                </div>
              </button>
            ))}
          </div>

          {active && (
            <div className="lg:col-span-8 rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-atelier-border">
                {editing ? (
                  <input
                    value={draftTitle}
                    onChange={(e) => setDraftTitle(e.target.value)}
                    className="flex-1 px-2.5 py-1 rounded border border-atelier-accent bg-atelier-bg text-sm font-semibold"
                  />
                ) : (
                  <h2 className="font-display text-2xl text-atelier-text">{active.title}</h2>
                )}
                <div className="flex flex-wrap items-center gap-1.5">
                  {editing ? (
                    <>
                      <button
                        type="button"
                        onClick={saveEdit}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md bg-atelier-accent text-atelier-accent-fg text-xs font-medium"
                      >
                        <Check size={12} /> Save
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditing(false)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-atelier-border text-xs"
                      >
                        <X size={12} /> Cancel
                      </button>
                    </>
                  ) : (
                    <>
                      <button
                        type="button"
                        onClick={() => startEdit(active)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-atelier-border text-xs hover:bg-atelier-surface"
                      >
                        <Edit3 size={12} /> Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(active)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-md border border-atelier-border text-xs text-atelier-danger hover:bg-atelier-surface"
                      >
                        <Trash2 size={12} /> Delete
                      </button>
                    </>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {['md', 'txt', 'csv', 'pdf', 'docx'].map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    onClick={() => downloadArtifactExport(active.id, fmt, active.title)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-atelier-border bg-atelier-surface text-[11px] font-medium text-atelier-text hover:border-atelier-accent"
                  >
                    <Download size={11} className="text-atelier-accent" /> Export {fmt.toUpperCase()}
                  </button>
                ))}
              </div>

              {editing ? (
                <textarea
                  value={draftContent}
                  onChange={(e) => setDraftContent(e.target.value)}
                  rows={16}
                  className="w-full p-3 rounded-xl border border-atelier-border bg-atelier-bg font-mono text-xs text-atelier-text leading-relaxed"
                />
              ) : (
                <div className="prose-atelier">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{active.content}</ReactMarkdown>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
