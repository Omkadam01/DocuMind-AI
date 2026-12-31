import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import {
  Copy, Check, RotateCcw, Globe, FileText, User, Edit3,
  Download, Sparkles, AlertCircle,
} from 'lucide-react'
import { BrandMark } from './BrandLogo'
import { useStore } from '../lib/store'

function renderWithCitations(text, citations, openInspector) {
  if (!text) return null
  // Convert bracketed citations outside code spans and fences into interactive pills.
  const enhanced = text.replace(
    /(```[\s\S]*?```|`[^`]*`)|\[([CW]\d+)\]|【([CW]\d+)】/g,
    (match, codeSpan, squareId, cornerId) => {
      const citationId = squareId || cornerId
      return codeSpan ? match : `[${citationId}](#cite-${citationId})`
    }
  )
  const citeMap = new Map((citations || []).map((c) => [c.id, c]))

  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        a: ({ href, children, ...props }) => {
          if (href?.startsWith('#cite-')) {
            const id = href.slice(6)
            const target = citeMap.get(id)
            if (target) {
              return (
                <button
                  type="button"
                  onClick={() => openInspector(target)}
                  className="citation-pill"
                  title={
                    target.kind === 'web'
                      ? target.title
                      : `${target.filename} · Page ${target.page_number}`
                  }
                >
                  {id}
                  {target.kind === 'document' && target.page_number ? `·p${target.page_number}` : ''}
                </button>
              )
            }
          }
          return (
            <a href={href} target="_blank" rel="noopener noreferrer" {...props}>
              {children}
            </a>
          )
        },
      }}
    >
      {enhanced}
    </ReactMarkdown>
  )
}

export default function Message({
  message,
  isStreaming,
  onFollowUp,
  onRegenerate,
  onEditSubmit,
  onSaveArtifact,
}) {
  const { openInspector } = useStore()
  const isUser = message.role === 'user'
  const [copied, setCopied] = useState(false)
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(message.content || '')

  const copy = () => {
    navigator.clipboard.writeText(message.content || '')
    setCopied(true)
    setTimeout(() => setCopied(false), 1800)
  }

  const docCitations = (message.citations || []).filter((c) => c.kind === 'document')
  const webCitations = (message.citations || []).filter((c) => c.kind === 'web')

  return (
    <article className={`group flex gap-3.5 py-5 ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
      <div className="flex-shrink-0 mt-0.5">
        {isUser ? (
          <div className="w-7 h-7 rounded-lg bg-atelier-surface border border-atelier-border flex items-center justify-center text-atelier-muted">
            <User size={14} />
          </div>
        ) : (
          <BrandMark size={28} />
        )}
      </div>

      <div className={`flex-1 min-w-0 ${isUser ? 'flex flex-col items-end' : ''}`}>
        {isUser ? (
          editing ? (
            <div className="w-full max-w-[82%] space-y-2">
              <textarea
                autoFocus
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                rows={3}
                className="w-full px-3.5 py-2.5 rounded-xl border border-atelier-accent bg-atelier-elevated text-sm text-atelier-text"
              />
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setEditing(false)}
                  className="px-3 py-1.5 rounded-lg text-xs text-atelier-muted hover:bg-atelier-surface"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setEditing(false)
                    onEditSubmit?.(draft)
                  }}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-atelier-accent text-atelier-accent-fg"
                >
                  Resubmit
                </button>
              </div>
            </div>
          ) : (
            <div className="max-w-[82%] space-y-1">
              <div className="px-4 py-2.5 rounded-2xl rounded-tr-sm bg-atelier-surface border border-atelier-border text-sm text-atelier-text leading-relaxed whitespace-pre-wrap">
                {message.content}
              </div>
              {onEditSubmit && (
                <div className="flex justify-end opacity-0 group-hover:opacity-100 transition-opacity">
                  <button
                    type="button"
                    onClick={() => {
                      setDraft(message.content)
                      setEditing(true)
                    }}
                    className="inline-flex items-center gap-1 text-[11px] text-atelier-subtle hover:text-atelier-text px-1.5 py-0.5 rounded"
                  >
                    <Edit3 size={11} /> Edit
                  </button>
                </div>
              )}
            </div>
          )
        ) : (
          <div className="max-w-[96%] space-y-3">
            {/* Evidence status banner when sample or insufficient */}
            {message.evidence_status === 'sample' && (
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-atelier-amber-soft text-atelier-amber text-[11px] font-medium">
                <Sparkles size={11} /> Preloaded sample introduction — ask a live question below
              </div>
            )}
            {message.evidence_status === 'insufficient' && !isStreaming && (
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-atelier-amber-soft text-atelier-amber text-[11px] font-medium">
                <AlertCircle size={11} /> Limited or no document evidence available
              </div>
            )}

            {/* Answer body */}
            <div className={`prose-atelier ${isStreaming ? 'stream-caret' : ''}`}>
              {message.content
                ? renderWithCitations(message.content, message.citations, openInspector)
                : isStreaming && (
                    <span className="text-xs text-atelier-subtle">Preparing grounded response…</span>
                  )}
            </div>

            {/* Interactive Source Pills */}
            {!isStreaming && (docCitations.length > 0 || webCitations.length > 0) && (
              <div className="pt-2 border-t border-atelier-border/70 flex flex-wrap gap-1.5">
                {docCitations.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => openInspector(c)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-atelier-border bg-atelier-surface hover:border-atelier-accent/50 text-[11px] text-atelier-text transition-colors"
                  >
                    <FileText size={11} className="text-atelier-accent" />
                    <span className="font-mono font-semibold text-atelier-accent">{c.id}</span>
                    <span className="truncate max-w-[160px] text-atelier-muted">{c.filename}</span>
                    <span className="font-mono text-atelier-subtle">p.{c.page_number}</span>
                  </button>
                ))}
                {webCitations.map((c) => (
                  <button
                    key={c.id}
                    type="button"
                    onClick={() => openInspector(c)}
                    className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-atelier-border bg-atelier-surface hover:border-atelier-accent/50 text-[11px] text-atelier-text transition-colors"
                  >
                    <Globe size={11} className="text-atelier-accent" />
                    <span className="font-mono font-semibold text-atelier-accent">{c.id}</span>
                    <span className="truncate max-w-[160px] text-atelier-muted">{c.title}</span>
                  </button>
                ))}
              </div>
            )}

            {/* Actions & Metadata */}
            {!isStreaming && message.content && (
              <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={copy}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] text-atelier-subtle hover:text-atelier-text hover:bg-atelier-surface transition-colors"
                    aria-label="Copy response"
                  >
                    {copied ? <Check size={12} className="text-atelier-accent" /> : <Copy size={12} />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  {onRegenerate && (
                    <button
                      type="button"
                      onClick={onRegenerate}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] text-atelier-subtle hover:text-atelier-text hover:bg-atelier-surface transition-colors"
                    >
                      <RotateCcw size={12} /> Regenerate
                    </button>
                  )}
                  {onSaveArtifact && (
                    <button
                      type="button"
                      onClick={() => onSaveArtifact(message)}
                      className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] text-atelier-subtle hover:text-atelier-text hover:bg-atelier-surface transition-colors"
                    >
                      <Download size={12} /> Save artifact
                    </button>
                  )}
                </div>
                <div className="flex items-center gap-2 text-[10px] font-mono text-atelier-subtle">
                  {message.retrieval_mode && <span>{message.retrieval_mode}</span>}
                  {message.model && <span>· {message.model}</span>}
                </div>
              </div>
            )}

            {/* Suggested follow-ups */}
            {!isStreaming && message.follow_ups?.length > 0 && onFollowUp && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {message.follow_ups.slice(0, 3).map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => onFollowUp(q)}
                    className="px-2.5 py-1 rounded-full border border-atelier-border bg-atelier-elevated hover:border-atelier-accent/50 text-[11px] text-atelier-muted hover:text-atelier-text transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </article>
  )
}
