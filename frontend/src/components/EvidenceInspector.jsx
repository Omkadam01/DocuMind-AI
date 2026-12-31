import React, { useEffect, useState } from 'react'
import { X, FileText, Globe, ExternalLink, ChevronLeft, ChevronRight, Loader2, Eye } from 'lucide-react'
import { useStore } from '../lib/store'
import { getDocumentPages, fetchDocumentBlobUrl } from '../lib/api'

export default function EvidenceInspector() {
  const { inspectorOpen, inspectorCitation, inspectorWidth, setInspectorWidth, closeInspector } = useStore()
  const [pages, setPages] = useState([])
  const [activePage, setActivePage] = useState(1)
  const [loading, setLoading] = useState(false)
  const [viewMode, setViewMode] = useState('text') // text | pdf
  const [blobUrl, setBlobUrl] = useState(null)

  useEffect(() => {
    if (!inspectorOpen || !inspectorCitation) return
    setViewMode('text')
    if (blobUrl) {
      URL.revokeObjectURL(blobUrl)
      setBlobUrl(null)
    }
    if (inspectorCitation.kind === 'document' && inspectorCitation.document_id) {
      setLoading(true)
      setActivePage(inspectorCitation.page_number || 1)
      getDocumentPages(inspectorCitation.document_id)
        .then((data) => {
          setPages(data.pages || [])
        })
        .catch(() => setPages([]))
        .finally(() => setLoading(false))
    } else {
      setPages([])
    }
  }, [inspectorOpen, inspectorCitation])

  useEffect(() => {
    if (viewMode === 'pdf' && inspectorCitation?.document_id && !blobUrl) {
      fetchDocumentBlobUrl(inspectorCitation.document_id)
        .then((url) => setBlobUrl(url))
        .catch(() => setViewMode('text'))
    }
  }, [viewMode, inspectorCitation, blobUrl])

  useEffect(() => {
    return () => {
      if (blobUrl) URL.revokeObjectURL(blobUrl)
    }
  }, [blobUrl])

  if (!inspectorOpen || !inspectorCitation) return null

  const isWeb = inspectorCitation.kind === 'web'
  const currentPageObj = pages.find((p) => p.page_number === activePage) || pages[0]
  const snippetProbe = (inspectorCitation.snippet || '').slice(0, 70).trim()

  const highlightText = (text) => {
    if (!text) return 'No extracted text available for this page.'
    if (!snippetProbe) return text
    const idx = text.toLowerCase().indexOf(snippetProbe.toLowerCase().slice(0, 40))
    if (idx === -1) return text
    const len = Math.min(260, text.length - idx)
    return (
      <>
        {text.slice(0, idx)}
        <mark className="bg-atelier-amber-soft text-atelier-text px-0.5 rounded">{text.slice(idx, idx + len)}</mark>
        {text.slice(idx + len)}
      </>
    )
  }

  return (
    <aside
      style={{ width: `${inspectorWidth}px` }}
      className="h-full max-w-[92vw] flex flex-col border-l border-atelier-border bg-atelier-elevated relative flex-shrink-0"
      aria-label="Evidence Inspector"
    >
      {/* Drag resize handle */}
      <div
        className="hidden lg:block absolute -left-1 top-0 bottom-0 w-2 cursor-col-resize hover:bg-atelier-accent/30 transition-colors"
        onMouseDown={(e) => {
          e.preventDefault()
          const startX = e.clientX
          const startW = inspectorWidth
          const onMove = (mv) => setInspectorWidth(startW + (startX - mv.clientX))
          const onUp = () => {
            window.removeEventListener('mousemove', onMove)
            window.removeEventListener('mouseup', onUp)
          }
          window.addEventListener('mousemove', onMove)
          window.addEventListener('mouseup', onUp)
        }}
        title="Drag to resize inspector"
      />

      {/* Header */}
      <div className="px-4 py-3 border-b border-atelier-border flex items-center justify-between bg-atelier-surface">
        <div className="flex items-center gap-2 min-w-0">
          <span className="citation-pill">{inspectorCitation.id}</span>
          <span className="text-xs font-semibold text-atelier-text truncate">
            {isWeb ? 'Web Source' : 'Evidence Inspector'}
          </span>
        </div>
        <button
          type="button"
          onClick={closeInspector}
          aria-label="Close evidence inspector"
          className="p-1.5 rounded-lg text-atelier-subtle hover:text-atelier-text hover:bg-atelier-bg"
        >
          <X size={15} />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {isWeb ? (
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-xs text-atelier-accent font-medium">
              <Globe size={14} /> External Web Reference
            </div>
            <h3 className="text-sm font-semibold text-atelier-text leading-snug">
              {inspectorCitation.title}
            </h3>
            <p className="text-xs text-atelier-muted leading-relaxed">{inspectorCitation.snippet}</p>
            {inspectorCitation.url && (
              <a
                href={inspectorCitation.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-atelier-accent-soft text-atelier-accent text-xs font-medium hover:underline"
              >
                Open source page <ExternalLink size={12} />
              </a>
            )}
          </div>
        ) : (
          <>
            <div className="rounded-xl border border-atelier-border bg-atelier-bg p-3">
              <div className="flex items-start gap-2.5">
                <FileText size={16} className="text-atelier-accent flex-shrink-0 mt-0.5" />
                <div className="min-w-0 flex-1">
                  <div className="text-xs font-semibold text-atelier-text break-words">
                    {inspectorCitation.filename}
                  </div>
                  <div className="text-[11px] text-atelier-subtle mt-0.5 font-mono">
                    Cited page: p.{inspectorCitation.page_number}
                    {inspectorCitation.chunk_id && ` · ${inspectorCitation.chunk_id.split(':').pop()}`}
                  </div>
                </div>
              </div>
            </div>

            {/* Retrieved passage */}
            <div className="rounded-xl border border-atelier-accent/25 bg-atelier-accent-soft p-3.5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-atelier-accent mb-1.5">
                Retrieved Passage
              </div>
              <p className="text-xs text-atelier-text leading-relaxed whitespace-pre-wrap">
                {inspectorCitation.full_text || inspectorCitation.snippet}
              </p>
            </div>

            {/* Page viewer switch */}
            <div className="flex items-center justify-between gap-2">
              <div className="flex p-0.5 rounded-lg bg-atelier-surface border border-atelier-border">
                <button
                  type="button"
                  onClick={() => setViewMode('text')}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium ${
                    viewMode === 'text' ? 'bg-atelier-elevated text-atelier-text shadow-atelier-sm' : 'text-atelier-muted'
                  }`}
                >
                  Page text
                </button>
                {inspectorCitation.filename?.toLowerCase().endsWith('.pdf') && (
                  <button
                    type="button"
                    onClick={() => setViewMode('pdf')}
                    className={`px-2.5 py-1 rounded text-[11px] font-medium flex items-center gap-1 ${
                      viewMode === 'pdf' ? 'bg-atelier-elevated text-atelier-text shadow-atelier-sm' : 'text-atelier-muted'
                    }`}
                  >
                    <Eye size={11} /> PDF
                  </button>
                )}
              </div>

              {pages.length > 0 && (
                <div className="flex items-center gap-1 text-xs">
                  <button
                    type="button"
                    disabled={activePage <= 1}
                    onClick={() => setActivePage((p) => Math.max(1, p - 1))}
                    aria-label="Previous page"
                    className="p-1 rounded border border-atelier-border hover:bg-atelier-surface disabled:opacity-40"
                  >
                    <ChevronLeft size={13} />
                  </button>
                  <span className="font-mono text-[11px] px-1.5 text-atelier-muted">
                    {activePage} / {pages.length}
                  </span>
                  <button
                    type="button"
                    disabled={activePage >= pages.length}
                    onClick={() => setActivePage((p) => Math.min(pages.length, p + 1))}
                    aria-label="Next page"
                    className="p-1 rounded border border-atelier-border hover:bg-atelier-surface disabled:opacity-40"
                  >
                    <ChevronRight size={13} />
                  </button>
                </div>
              )}
            </div>

            {loading ? (
              <div className="py-10 flex items-center justify-center text-atelier-subtle text-xs gap-2">
                <Loader2 size={14} className="animate-spin" /> Loading source page…
              </div>
            ) : viewMode === 'pdf' && blobUrl ? (
              <iframe
                title={`PDF preview of ${inspectorCitation.filename}`}
                src={`${blobUrl}#page=${activePage}`}
                className="w-full h-[460px] rounded-xl border border-atelier-border bg-white"
              />
            ) : (
              <div className="rounded-xl border border-atelier-border bg-atelier-bg p-3.5 text-xs text-atelier-muted leading-relaxed whitespace-pre-wrap">
                {currentPageObj ? highlightText(currentPageObj.text) : 'Full page text not available.'}
              </div>
            )}
          </>
        )}
      </div>
    </aside>
  )
}
