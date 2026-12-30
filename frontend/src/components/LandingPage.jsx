import React from 'react'
import {
  ArrowRight, BookOpen, FlaskConical, GraduationCap, ShieldCheck,
  SearchCheck, FileDown, Github, Sparkles, Moon, Sun,
} from 'lucide-react'
import BrandLogo from './BrandLogo'
import { useStore } from '../lib/store'

export default function LandingPage({ onStart, onTryDemo, demoLoading }) {
  const { theme, setTheme } = useStore()

  const capabilities = [
    {
      icon: SearchCheck,
      title: 'Hybrid RAG Retrieval',
      desc: 'Combines BM25 keyword precision with semantic vector ranking via Reciprocal Rank Fusion and balanced multi-document allocation.',
    },
    {
      icon: BookOpen,
      title: 'Interactive Evidence Inspector',
      desc: 'Every passage preserves its exact source filename and page number. Click inline [C1] citations to inspect and verify the passage.',
    },
    {
      icon: FlaskConical,
      title: 'Research Studio',
      desc: 'Budget-aware cross-document summaries, side-by-side comparisons, contradictions, methodology extraction, and gap analysis.',
    },
    {
      icon: GraduationCap,
      title: 'Study Studio',
      desc: 'Turn dense readings into interactive flashcards, graded MCQs with explanations, structured notes, and key definitions.',
    },
    {
      icon: FileDown,
      title: 'Artifacts & Real Exports',
      desc: 'Edit generated reports before exporting to clean Markdown, plain text, CSV, PDF, or OpenXML Word (.docx) with citation lists.',
    },
    {
      icon: ShieldCheck,
      title: 'Isolated & Persistent Workspaces',
      desc: 'Authentication, ownership enforcement, SHA-256 deduplication, prompt-injection boundaries, and restart-safe SQLite storage.',
    },
  ]

  return (
    <div className="min-h-screen bg-atelier-bg text-atelier-text">
      {/* Top Nav */}
      <header className="sticky top-0 z-30 border-b border-atelier-border bg-atelier-bg/90 backdrop-blur">
        <div className="max-w-6xl mx-auto px-5 h-16 flex items-center justify-between">
          <BrandLogo size={30} subtitle="v3.0 · The Knowledge Atelier" />
          <div className="flex items-center gap-2.5">
            <a
              href="https://github.com/Omkadam01/DocuMind-AI"
              target="_blank"
              rel="noopener noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface transition-colors"
            >
              <Github size={14} /> GitHub
            </a>
            <button
              type="button"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              aria-label="Toggle theme"
              className="p-2 rounded-lg border border-atelier-border text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface transition-colors"
            >
              {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
            </button>
            <button
              type="button"
              onClick={onStart}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-atelier-accent text-atelier-accent-fg text-xs font-semibold hover:bg-atelier-accent-hover transition-colors"
            >
              Open Workspace <ArrowRight size={13} />
            </button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <main>
        <section className="max-w-6xl mx-auto px-5 pt-16 pb-14 lg:pt-22">
          <div className="grid lg:grid-cols-12 gap-10 items-center">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-atelier-accent-soft text-atelier-accent text-[11px] font-semibold tracking-wide uppercase mb-5">
                <Sparkles size={12} /> Evidence-grounded document intelligence
              </div>
              <h1 className="font-display text-5xl sm:text-6xl leading-[1.06] tracking-tight text-atelier-text">
                Turn information into <span className="italic text-atelier-accent">intelligence.</span>
              </h1>
              <p className="mt-5 text-base text-atelier-muted leading-relaxed max-w-xl">
                DocuMind AI is an editorial research workspace built for students, engineers, researchers, and analysts. Upload PDF, DOCX, TXT, or Markdown sources — ask complex questions, stream grounded answers over SSE, and verify every claim against exact source pages.
              </p>

              <div className="mt-8 flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={onTryDemo}
                  disabled={demoLoading}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-atelier-accent text-atelier-accent-fg text-sm font-semibold hover:bg-atelier-accent-hover shadow-atelier-sm transition-all disabled:opacity-60"
                >
                  {demoLoading ? 'Preparing sample workspace…' : 'Try sample workspace'}
                  <ArrowRight size={15} />
                </button>
                <button
                  type="button"
                  onClick={onStart}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl border border-atelier-border-strong bg-atelier-elevated text-atelier-text text-sm font-medium hover:bg-atelier-surface transition-colors"
                >
                  Start using DocuMind
                </button>
              </div>

              <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs text-atelier-subtle">
                <span>• True SSE streaming</span>
                <span>• Page-verified citations</span>
                <span>• Restart-safe persistence</span>
                <span>• Free-tier Groq LLaMA 3.3</span>
              </div>
            </div>

            {/* Interactive Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-2xl border border-atelier-border bg-atelier-elevated shadow-atelier overflow-hidden">
                <div className="px-4 py-3 border-b border-atelier-border bg-atelier-surface flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-medium text-atelier-text">
                    <span className="w-2 h-2 rounded-full bg-atelier-accent" />
                    Workspace Preview
                  </div>
                  <span className="font-mono text-[10px] text-atelier-subtle">hybrid-rrf · SSE</span>
                </div>
                <div className="p-4 space-y-3">
                  <div className="flex justify-end">
                    <div className="max-w-[85%] rounded-xl rounded-tr-sm bg-atelier-surface border border-atelier-border px-3.5 py-2 text-xs text-atelier-text">
                      Why does hybrid retrieval beat dense-only search on technical docs?
                    </div>
                  </div>
                  <div className="rounded-xl border border-atelier-border bg-atelier-bg p-3.5 text-xs text-atelier-text leading-relaxed space-y-2">
                    <p>
                      Hybrid retrieval pairs sparse <strong>BM25 lexical scoring</strong> with dense semantic ranking via Reciprocal Rank Fusion (RRF), reducing missed acronyms, API flags, and exact identifiers.
                      <span className="citation-pill ml-1">C1 · p.1</span>
                    </p>
                    <p className="text-atelier-muted">
                      Each chunk preserves immutable page metadata during ingestion so citations stay anchored to exact source pages.
                      <span className="citation-pill ml-1">C2 · p.2</span>
                    </p>
                  </div>
                  <div className="rounded-xl border border-atelier-accent/25 bg-atelier-accent-soft p-3 text-[11px] text-atelier-text">
                    <div className="font-semibold text-atelier-accent mb-1 flex items-center justify-between">
                      <span>Evidence Inspector · C1</span>
                      <span className="font-mono">Page 1</span>
                    </div>
                    <p className="text-atelier-muted leading-snug">
                      “Hybrid Retrieval-Augmented Generation (RAG) combines sparse lexical scoring (BM25) with dense semantic embeddings…”
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Workflow */}
        <section className="border-y border-atelier-border bg-atelier-surface/60">
          <div className="max-w-6xl mx-auto px-5 py-12">
            <h2 className="font-display text-3xl text-atelier-text mb-6">From raw files to verified insight</h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {[
                ['01', 'Ingest & Deduplicate', 'Upload PDF, DOCX, TXT, or Markdown with SHA-256 hashing and real XHR upload progress.'],
                ['02', 'Page-Aware Indexing', 'Text is extracted per page and split with stable chunk IDs persisted in SQLite WAL storage.'],
                ['03', 'Hybrid Retrieval', 'BM25 + semantic scoring fused with Reciprocal Rank Fusion and balanced multi-doc allocation.'],
                ['04', 'Verify & Export', 'Inspect cited passages side-by-side, synthesize in Research/Study Studios, and export reports.'],
              ].map(([num, title, desc]) => (
                <div key={num} className="rounded-xl border border-atelier-border bg-atelier-elevated p-4">
                  <div className="font-mono text-xs font-semibold text-atelier-accent mb-2">{num}</div>
                  <h3 className="text-sm font-semibold text-atelier-text mb-1">{title}</h3>
                  <p className="text-xs text-atelier-muted leading-relaxed">{desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Capabilities */}
        <section className="max-w-6xl mx-auto px-5 py-16">
          <div className="max-w-2xl mb-10">
            <h2 className="font-display text-3xl sm:text-4xl text-atelier-text">Built for serious document work</h2>
            <p className="text-sm text-atelier-muted mt-2">
              Every control connects to a live FastAPI endpoint — no simulated streaming, no arbitrary confidence badges, and no hidden cross-user state.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {capabilities.map((c) => (
              <div
                key={c.title}
                className="rounded-2xl border border-atelier-border bg-atelier-elevated p-5 hover:border-atelier-border-strong transition-colors"
              >
                <div className="w-9 h-9 rounded-lg bg-atelier-accent-soft text-atelier-accent flex items-center justify-center mb-3">
                  <c.icon size={18} />
                </div>
                <h3 className="text-sm font-semibold text-atelier-text mb-1.5">{c.title}</h3>
                <p className="text-xs text-atelier-muted leading-relaxed">{c.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-atelier-border bg-atelier-surface/40">
        <div className="max-w-6xl mx-auto px-5 py-8 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-atelier-subtle">
          <div>
            <strong className="text-atelier-text font-medium">DocuMind AI v3.0.0</strong> · Created by Om Kiran Kadam
          </div>
          <div className="flex items-center gap-4">
            <span>Privacy: Documents are stored in your isolated workspace; retrieved excerpts are sent to Groq only during live queries.</span>
          </div>
        </div>
      </footer>
    </div>
  )
}
