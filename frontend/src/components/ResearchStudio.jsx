import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { FlaskConical, Loader2, Play, FileText, Download } from 'lucide-react'
import toast from 'react-hot-toast'
import { runResearchTask, listArtifacts, downloadArtifactExport, apiErrorMessage } from '../lib/api'
import { useStore } from '../lib/store'

const TASKS = [
  { id: 'summary', label: 'Executive Summary', desc: 'Budget-aware synthesis across start, middle & end pages' },
  { id: 'compare', label: 'Cross-Document Comparison', desc: 'Side-by-side table, agreements & divergences' },
  { id: 'findings', label: 'Key Findings', desc: 'Numbered evidence-backed claims & implications' },
  { id: 'contradictions', label: 'Contradictions', desc: 'Conflicting numbers, assumptions & tensions' },
  { id: 'methodology', label: 'Methodology Extraction', desc: 'Methods, datasets, metrics & limitations' },
  { id: 'gaps', label: 'Research Gaps', desc: 'Open questions & follow-up directions' },
  { id: 'table', label: 'Structured Table', desc: 'Extract facts, metrics & dates into Markdown table' },
]

export default function ResearchStudio() {
  const { activeSession, documents, selectedModel, openInspector, setArtifacts } = useStore()
  const [task, setTask] = useState('compare')
  const [focus, setFocus] = useState('')
  const [selectedIds, setSelectedIds] = useState([])
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState(null)

  const toggleDoc = (id) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const handleRun = async () => {
    if (!activeSession) return toast.error('Select a workspace first')
    if (!documents.length) return toast.error('Upload at least one document first')
    setRunning(true)
    try {
      const data = await runResearchTask({
        session_id: activeSession.id,
        task,
        document_ids: selectedIds.length ? selectedIds : undefined,
        custom_focus: focus,
        model: selectedModel,
        save_artifact: true,
      })
      setResult(data)
      if (activeSession) {
        const arts = await listArtifacts(activeSession.id)
        setArtifacts(arts)
      }
      toast.success('Research report generated and saved to Artifacts')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Research run failed'))
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 max-w-5xl w-full mx-auto space-y-6">
      <div>
        <div className="flex items-center gap-2 text-atelier-accent text-xs font-semibold uppercase tracking-wider mb-1">
          <FlaskConical size={14} /> Research Studio
        </div>
        <h1 className="font-display text-3xl text-atelier-text">Deep document synthesis & analysis</h1>
        <p className="text-sm text-atelier-muted mt-1">
          Every run samples across the full length of your selected documents and saves an editable artifact with citations.
        </p>
      </div>

      {/* Task selector */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
        {TASKS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTask(t.id)}
            className={`p-3.5 rounded-xl border text-left transition-colors ${
              task === t.id
                ? 'border-atelier-accent bg-atelier-accent-soft'
                : 'border-atelier-border bg-atelier-elevated hover:border-atelier-border-strong'
            }`}
          >
            <div className="text-xs font-semibold text-atelier-text">{t.label}</div>
            <div className="text-[11px] text-atelier-muted mt-1 leading-snug">{t.desc}</div>
          </button>
        ))}
      </div>

      {/* Scope & Focus */}
      <div className="rounded-2xl border border-atelier-border bg-atelier-elevated p-4 space-y-4">
        <div>
          <div className="text-xs font-medium text-atelier-muted mb-2">
            Documents in scope ({selectedIds.length ? `${selectedIds.length} selected` : `All ${documents.length}`})
          </div>
          <div className="flex flex-wrap gap-1.5">
            {documents.map((d) => {
              const active = selectedIds.includes(d.id)
              return (
                <button
                  key={d.id}
                  type="button"
                  onClick={() => toggleDoc(d.id)}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] border transition-colors ${
                    active
                      ? 'bg-atelier-accent text-atelier-accent-fg border-atelier-accent'
                      : 'bg-atelier-surface text-atelier-text border-atelier-border hover:border-atelier-accent/50'
                  }`}
                >
                  <FileText size={11} /> {d.display_name}
                </button>
              )
            })}
            {!documents.length && (
              <span className="text-xs text-atelier-subtle">Upload documents in the Library tab first.</span>
            )}
          </div>
        </div>

        <div className="flex flex-col sm:flex-row gap-2.5">
          <input
            value={focus}
            onChange={(e) => setFocus(e.target.value)}
            placeholder="Optional focus instruction (e.g. emphasize evaluation metrics or financial risks)…"
            className="flex-1 px-3.5 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          />
          <button
            type="button"
            onClick={handleRun}
            disabled={running || !documents.length}
            className="inline-flex items-center justify-center gap-2 px-5 py-2 rounded-lg bg-atelier-accent text-atelier-accent-fg text-sm font-semibold hover:bg-atelier-accent-hover disabled:opacity-50"
          >
            {running ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
            {running ? 'Analyzing…' : 'Run Analysis'}
          </button>
        </div>
      </div>

      {/* Output */}
      {result && (
        <div className="rounded-2xl border border-atelier-border bg-atelier-elevated p-6 space-y-4 shadow-atelier-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-atelier-border">
            <div className="text-xs font-semibold text-atelier-accent uppercase tracking-wider">
              {TASKS.find((t) => t.id === result.task)?.label} · {result.model}
            </div>
            {result.artifact && (
              <div className="flex gap-1.5">
                {['md', 'pdf', 'docx'].map((fmt) => (
                  <button
                    key={fmt}
                    type="button"
                    onClick={() => downloadArtifactExport(result.artifact.id, fmt, result.artifact.title)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-atelier-border bg-atelier-surface text-[11px] font-medium hover:border-atelier-accent"
                  >
                    <Download size={11} /> {fmt.toUpperCase()}
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="prose-atelier">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{result.content}</ReactMarkdown>
          </div>
          {result.citations?.length > 0 && (
            <div className="pt-3 border-t border-atelier-border flex flex-wrap gap-1.5">
              {result.citations.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => openInspector(c)}
                  className="citation-pill"
                >
                  {c.id} · {c.filename.slice(0, 20)} p.{c.page_number}
                </button>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
