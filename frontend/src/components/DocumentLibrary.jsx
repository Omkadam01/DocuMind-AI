import React, { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import {
  Upload, FileText, Trash2, RefreshCw, Search, CheckCircle2,
  Eye, Tag, Loader2, FolderPlus,
} from 'lucide-react'
import toast from 'react-hot-toast'
import {
  uploadDocs, getDocuments, deleteDocument, reindexDocument,
  updateDocument, apiErrorMessage,
} from '../lib/api'
import { useStore } from '../lib/store'

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB']
  const i = Math.min(sizes.length - 1, Math.floor(Math.log(bytes) / Math.log(k)))
  return `${(bytes / Math.pow(k, i)).toFixed(i === 0 ? 0 : 1)} ${sizes[i]}`
}

export default function DocumentLibrary() {
  const {
    activeSession, documents, setDocuments, selectedDocIds, setSelectedDocIds, openInspector,
  } = useStore()
  const [search, setSearch] = useState('')
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [stageLabel, setStageLabel] = useState('')
  const [sortBy, setSortBy] = useState('date')

  const refresh = async () => {
    if (!activeSession) return
    const docs = await getDocuments(activeSession.id)
    setDocuments(docs)
  }

  const onDrop = useCallback(async (acceptedFiles) => {
    if (!activeSession) {
      toast.error('Create or select a workspace first')
      return
    }
    if (!acceptedFiles.length) return
    setUploading(true)
    setProgress(0)
    setStageLabel(`Uploading ${acceptedFiles.length} file(s)…`)
    try {
      const res = await uploadDocs(activeSession.id, acceptedFiles, (pct) => {
        setProgress(pct)
        if (pct >= 100) setStageLabel('Parsing, chunking, and indexing passages…')
      })
      await refresh()
      const dups = res.indexed.filter((d) => d.duplicate).length
      const added = res.indexed.length - dups
      if (added > 0) toast.success(`Indexed ${added} document(s) — ${res.total_chunks} chunks`)
      if (dups > 0) toast(`${dups} duplicate file(s) skipped via SHA-256 hash`)
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Upload failed'))
    } finally {
      setUploading(false)
      setProgress(0)
      setStageLabel('')
    }
  }, [activeSession])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: true,
    accept: {
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
      'text/plain': ['.txt'],
      'text/markdown': ['.md'],
    },
  })

  const toggleSelect = (id) => {
    setSelectedDocIds(
      selectedDocIds.includes(id)
        ? selectedDocIds.filter((x) => x !== id)
        : [...selectedDocIds, id]
    )
  }

  const handleDelete = async (doc) => {
    try {
      await deleteDocument(doc.id)
      setSelectedDocIds(selectedDocIds.filter((x) => x !== doc.id))
      await refresh()
      toast.success(`Removed ${doc.display_name}`)
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Delete failed'))
    }
  }

  const handleReindex = async (doc) => {
    try {
      await reindexDocument(doc.id)
      await refresh()
      toast.success(`Reindexed ${doc.display_name}`)
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Reindex failed'))
    }
  }

  const handleTagAdd = async (doc) => {
    const raw = window.prompt('Enter a tag for this document (e.g. literature, Q4, spec):')
    if (!raw?.trim()) return
    const nextTags = Array.from(new Set([...(doc.tags || []), raw.trim().slice(0, 24)]))
    try {
      await updateDocument(doc.id, { tags: nextTags })
      await refresh()
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not update tag'))
    }
  }

  const filtered = documents
    .filter((d) =>
      (d.display_name || '').toLowerCase().includes(search.toLowerCase()) ||
      (d.tags || []).some((t) => t.toLowerCase().includes(search.toLowerCase()))
    )
    .sort((a, b) => {
      if (sortBy === 'name') return (a.display_name || '').localeCompare(b.display_name || '')
      if (sortBy === 'pages') return (b.pages || 0) - (a.pages || 0)
      return new Date(b.uploaded_at || 0) - new Date(a.uploaded_at || 0)
    })

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 max-w-5xl w-full mx-auto space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl text-atelier-text">Document Library</h1>
          <p className="text-sm text-atelier-muted mt-1">
            Upload PDF, DOCX, TXT, or Markdown files. Originals and page-aware chunks persist across restarts.
          </p>
        </div>
        {selectedDocIds.length > 0 && (
          <button
            type="button"
            onClick={() => setSelectedDocIds([])}
            className="text-xs font-medium text-atelier-accent hover:underline"
          >
            Clear scope ({selectedDocIds.length} selected)
          </button>
        )}
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`rounded-2xl border-2 border-dashed p-8 text-center cursor-pointer transition-colors ${
          isDragActive
            ? 'border-atelier-accent bg-atelier-accent-soft'
            : 'border-atelier-border-strong bg-atelier-elevated hover:border-atelier-accent/60'
        }`}
      >
        <input {...getInputProps()} />
        {uploading ? (
          <div className="max-w-sm mx-auto space-y-3">
            <Loader2 size={24} className="mx-auto text-atelier-accent animate-spin" />
            <div className="text-xs font-medium text-atelier-text">{stageLabel}</div>
            <div className="h-2 rounded-full bg-atelier-surface overflow-hidden">
              <div
                className="h-full bg-atelier-accent transition-all duration-200"
                style={{ width: `${progress}%` }}
              />
            </div>
            <div className="font-mono text-[11px] text-atelier-subtle">{progress}% uploaded</div>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="w-11 h-11 rounded-xl bg-atelier-accent-soft text-atelier-accent mx-auto flex items-center justify-center">
              <Upload size={20} />
            </div>
            <div className="text-sm font-medium text-atelier-text">
              {isDragActive ? 'Drop files to index them' : 'Drag & drop files here, or click to browse'}
            </div>
            <div className="text-xs text-atelier-subtle">
              Supports PDF, DOCX, TXT, MD · Max 25 MB per file · SHA-256 duplicate protection
            </div>
          </div>
        )}
      </div>

      {/* Search & Sort */}
      <div className="flex flex-wrap items-center gap-3">
        <div className="flex-1 min-w-[200px] relative">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-atelier-subtle" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by filename or tag…"
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-atelier-border bg-atelier-elevated text-sm text-atelier-text"
          />
        </div>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value)}
          className="px-3 py-2 rounded-lg border border-atelier-border bg-atelier-elevated text-xs text-atelier-text"
          aria-label="Sort documents"
        >
          <option value="date">Newest first</option>
          <option value="name">Name (A–Z)</option>
          <option value="pages">Most pages</option>
        </select>
      </div>

      {/* Document Grid */}
      {filtered.length === 0 ? (
        <div className="rounded-2xl border border-atelier-border bg-atelier-surface/50 py-14 text-center">
          <FolderPlus size={28} className="mx-auto text-atelier-subtle mb-2" />
          <p className="text-sm font-medium text-atelier-text">No documents match yet</p>
          <p className="text-xs text-atelier-muted mt-1">Upload a file above to build your evidence index.</p>
        </div>
      ) : (
        <div className="grid md:grid-cols-2 gap-3.5">
          {filtered.map((doc) => {
            const isSelected = selectedDocIds.includes(doc.id)
            return (
              <div
                key={doc.id}
                className={`rounded-xl border p-4 bg-atelier-elevated transition-colors ${
                  isSelected ? 'border-atelier-accent ring-1 ring-atelier-accent/30' : 'border-atelier-border'
                }`}
              >
                <div className="flex items-start gap-3">
                  <button
                    type="button"
                    onClick={() => toggleSelect(doc.id)}
                    className={`mt-0.5 w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 border ${
                      isSelected
                        ? 'bg-atelier-accent text-atelier-accent-fg border-atelier-accent'
                        : 'bg-atelier-accent-soft text-atelier-accent border-transparent'
                    }`}
                    title="Include/exclude from retrieval scope"
                  >
                    {isSelected ? <CheckCircle2 size={15} /> : <FileText size={15} />}
                  </button>
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-semibold text-atelier-text truncate">{doc.display_name}</div>
                    <div className="text-[11px] font-mono text-atelier-subtle mt-0.5">
                      {doc.pages}p · {doc.chunks} chunks · {formatBytes(doc.size_bytes)} · {doc.status}
                    </div>
                    {doc.tags?.length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-2">
                        {doc.tags.map((t) => (
                          <span
                            key={t}
                            className="px-2 py-0.5 rounded-full bg-atelier-surface border border-atelier-border text-[10px] text-atelier-muted"
                          >
                            #{t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                <div className="flex items-center justify-end gap-1 mt-3 pt-2.5 border-t border-atelier-border/70">
                  <button
                    type="button"
                    onClick={() =>
                      openInspector({
                        id: 'Preview',
                        kind: 'document',
                        document_id: doc.id,
                        filename: doc.display_name,
                        page_number: 1,
                        snippet: doc.summary || '',
                        full_text: doc.summary || 'Open a page below to read this document.',
                      })
                    }
                    className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
                  >
                    <Eye size={12} /> Preview
                  </button>
                  <button
                    type="button"
                    onClick={() => handleTagAdd(doc)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
                  >
                    <Tag size={12} /> Tag
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReindex(doc)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
                  >
                    <RefreshCw size={12} /> Reindex
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(doc)}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] text-atelier-danger hover:bg-atelier-surface"
                  >
                    <Trash2 size={12} /> Delete
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
