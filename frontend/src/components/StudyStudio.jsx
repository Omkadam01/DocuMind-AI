import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { GraduationCap, Loader2, Play, CheckCircle2, XCircle, RotateCw } from 'lucide-react'
import toast from 'react-hot-toast'
import { generateStudyMaterial, listArtifacts, apiErrorMessage } from '../lib/api'
import { useStore } from '../lib/store'

export default function StudyStudio() {
  const { activeSession, selectedModel, setArtifacts } = useStore()
  const [mode, setMode] = useState('flashcards')
  const [difficulty, setDifficulty] = useState('intermediate')
  const [count, setCount] = useState(6)
  const [topic, setTopic] = useState('')
  const [busy, setBusy] = useState(false)
  const [data, setData] = useState(null)
  const [flipped, setFlipped] = useState({})
  const [answers, setAnswers] = useState({})

  const handleGenerate = async () => {
    if (!activeSession) return toast.error('Select a workspace first')
    setBusy(true)
    setFlipped({})
    setAnswers({})
    try {
      const res = await generateStudyMaterial({
        session_id: activeSession.id,
        mode,
        difficulty,
        count,
        topic,
        model: selectedModel,
        save_artifact: true,
      })
      setData(res)
      const arts = await listArtifacts(activeSession.id)
      setArtifacts(arts)
      toast.success('Study set generated and saved')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not generate study material'))
    } finally {
      setBusy(false)
    }
  }

  const quizScore =
    data?.mode === 'quiz' && Array.isArray(data.items)
      ? data.items.reduce((acc, q, idx) => acc + (answers[idx] === q.correct_index ? 1 : 0), 0)
      : 0

  return (
    <div className="flex-1 overflow-y-auto px-6 py-6 max-w-5xl w-full mx-auto space-y-6">
      <div>
        <div className="flex items-center gap-2 text-atelier-accent text-xs font-semibold uppercase tracking-wider mb-1">
          <GraduationCap size={14} /> Study Studio
        </div>
        <h1 className="font-display text-3xl text-atelier-text">Active learning from your documents</h1>
        <p className="text-sm text-atelier-muted mt-1">
          Generate document-grounded flashcards, scored practice quizzes, key definitions, and structured study notes.
        </p>
      </div>

      {/* Controls */}
      <div className="rounded-2xl border border-atelier-border bg-atelier-elevated p-4 grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div>
          <label className="block text-[11px] font-medium text-atelier-muted mb-1">Format</label>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          >
            <option value="flashcards">Flashcards</option>
            <option value="quiz">Practice Quiz (MCQ)</option>
            <option value="definitions">Key Definitions</option>
            <option value="notes">Study Notes</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-atelier-muted mb-1">Difficulty</label>
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
            className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          >
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </select>
        </div>
        <div>
          <label className="block text-[11px] font-medium text-atelier-muted mb-1">Items</label>
          <input
            type="number"
            min={2}
            max={12}
            value={count}
            onChange={(e) => setCount(Number(e.target.value))}
            className="w-full px-3 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          />
        </div>
        <div className="flex items-end">
          <button
            type="button"
            onClick={handleGenerate}
            disabled={busy}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-atelier-accent text-atelier-accent-fg text-sm font-semibold hover:bg-atelier-accent-hover disabled:opacity-50"
          >
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
            {busy ? 'Generating…' : 'Generate'}
          </button>
        </div>
        <div className="sm:col-span-2 lg:col-span-4">
          <input
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Optional topic focus (leave blank to cover all indexed documents)…"
            className="w-full px-3.5 py-2 rounded-lg border border-atelier-border bg-atelier-bg text-sm text-atelier-text"
          />
        </div>
      </div>

      {/* Flashcards */}
      {data?.mode === 'flashcards' && Array.isArray(data.items) && (
        <div className="grid sm:grid-cols-2 gap-3.5">
          {data.items.map((card, i) => {
            const isFlipped = !!flipped[i]
            return (
              <button
                key={i}
                type="button"
                onClick={() => setFlipped((p) => ({ ...p, [i]: !p[i] }))}
                className={`text-left rounded-2xl border p-5 min-h-[150px] flex flex-col justify-between transition-colors ${
                  isFlipped
                    ? 'border-atelier-accent bg-atelier-accent-soft'
                    : 'border-atelier-border bg-atelier-elevated hover:border-atelier-border-strong'
                }`}
              >
                <div className="flex items-center justify-between text-[10px] font-mono text-atelier-subtle uppercase">
                  <span>{isFlipped ? 'Answer' : `Card ${i + 1}`}</span>
                  <span className="inline-flex items-center gap-1"><RotateCw size={10} /> Click to flip</span>
                </div>
                <p className="text-sm font-medium text-atelier-text mt-3 leading-relaxed">
                  {isFlipped ? card.back : card.front}
                </p>
                {card.citation && (
                  <span className="mt-3 text-[10px] font-mono text-atelier-accent">[{card.citation}]</span>
                )}
              </button>
            )
          })}
        </div>
      )}

      {/* Quiz */}
      {data?.mode === 'quiz' && Array.isArray(data.items) && (
        <div className="space-y-4">
          <div className="rounded-xl border border-atelier-border bg-atelier-surface px-4 py-2.5 flex items-center justify-between text-xs">
            <span className="font-medium text-atelier-text">
              Answered: {Object.keys(answers).length} / {data.items.length}
            </span>
            <span className="font-mono font-semibold text-atelier-accent">
              Score: {quizScore} / {data.items.length}
            </span>
          </div>
          {data.items.map((q, qi) => {
            const picked = answers[qi]
            const answered = picked !== undefined
            return (
              <div key={qi} className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 space-y-3">
                <div className="text-sm font-semibold text-atelier-text">
                  {qi + 1}. {q.question}
                </div>
                <div className="space-y-2">
                  {(q.options || []).map((opt, oi) => {
                    const isRight = oi === q.correct_index
                    const isChosen = picked === oi
                    let cls = 'border-atelier-border bg-atelier-bg hover:border-atelier-accent/50'
                    if (answered && isRight) cls = 'border-emerald-600 bg-emerald-500/10 text-atelier-text'
                    else if (answered && isChosen && !isRight) cls = 'border-atelier-danger bg-red-500/10'
                    return (
                      <button
                        key={oi}
                        type="button"
                        onClick={() => setAnswers((p) => ({ ...p, [qi]: oi }))}
                        className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg border text-left text-xs transition-colors ${cls}`}
                      >
                        <span>{opt}</span>
                        {answered && isRight && <CheckCircle2 size={14} className="text-emerald-600" />}
                        {answered && isChosen && !isRight && <XCircle size={14} className="text-atelier-danger" />}
                      </button>
                    )
                  })}
                </div>
                {answered && q.explanation && (
                  <p className="text-xs text-atelier-muted bg-atelier-surface rounded-lg p-3 leading-relaxed">
                    <strong className="text-atelier-text">Explanation:</strong> {q.explanation}
                    {q.citation && <span className="font-mono text-atelier-accent ml-1">[{q.citation}]</span>}
                  </p>
                )}
              </div>
            )
          })}
        </div>
      )}

      {/* Definitions */}
      {data?.mode === 'definitions' && Array.isArray(data.items) && (
        <div className="grid sm:grid-cols-2 gap-3">
          {data.items.map((item, i) => (
            <div key={i} className="rounded-xl border border-atelier-border bg-atelier-elevated p-4">
              <div className="text-sm font-semibold text-atelier-accent">{item.term}</div>
              <p className="text-xs text-atelier-muted mt-1.5 leading-relaxed">{item.definition}</p>
            </div>
          ))}
        </div>
      )}

      {/* Markdown notes or fallback */}
      {data && (!Array.isArray(data.items) || data.mode === 'notes') && (
        <div className="rounded-2xl border border-atelier-border bg-atelier-elevated p-6 prose-atelier">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{data.content}</ReactMarkdown>
        </div>
      )}
    </div>
  )
}
