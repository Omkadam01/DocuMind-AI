import React, { useEffect, useRef, useState } from 'react'
import {
  Send, Square, Globe, FileText, Sparkles, Scale, FlaskConical,
  Upload, Loader2,
} from 'lucide-react'
import toast from 'react-hot-toast'
import { useStore } from '../lib/store'
import { streamAskQuestion, createArtifact, listArtifacts, apiErrorMessage } from '../lib/api'
import Message from './Message'

const CHAT_MODES = [
  { id: 'document', label: 'Document-only', icon: FileText },
  { id: 'general', label: 'General AI', icon: Sparkles },
  { id: 'web', label: 'Web-assisted', icon: Globe },
  { id: 'comparative', label: 'Comparative', icon: Scale },
  { id: 'research', label: 'Research', icon: FlaskConical },
]

export default function ChatArea({ onNewSession }) {
  const {
    activeSession, messages, addMessage, setMessages,
    documents, selectedDocIds, chatMode, setChatMode,
    useWebSearch, setUseWebSearch, selectedModel, topK,
    isStreaming, setStreaming, setActivePanel, setArtifacts,
  } = useStore()

  const [input, setInput] = useState('')
  const [liveMsg, setLiveMsg] = useState(null)
  const [pipelineStatus, setPipelineStatus] = useState('')
  const abortRef = useRef(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, liveMsg, pipelineStatus])

  const stopGeneration = () => {
    abortRef.current?.abort()
    abortRef.current = null
    setStreaming(false)
    setPipelineStatus('')
    if (liveMsg?.content) {
      addMessage({ ...liveMsg, isStreaming: false })
    }
    setLiveMsg(null)
  }

  const sendQuestion = async (rawText, baseHistory = messages) => {
    const question = (rawText || '').trim()
    if (!question || isStreaming) return
    if (!activeSession) {
      toast.error('Start a new workspace first')
      return
    }

    setInput('')
    setStreaming(true)
    setPipelineStatus('Connecting to retrieval pipeline…')

    const userMsg = { role: 'user', content: question, timestamp: new Date().toISOString() }
    setMessages([...baseHistory, userMsg])

    const controller = new AbortController()
    abortRef.current = controller

    let accText = ''
    let accMeta = {
      role: 'assistant',
      content: '',
      citations: [],
      sources: [],
      page_refs: {},
      web_results: [],
      retrieval_mode: '',
      evidence_status: '',
      model: null,
      follow_ups: [],
      timestamp: new Date().toISOString(),
    }
    setLiveMsg({ ...accMeta })

    try {
      await streamAskQuestion(
        {
          session_id: activeSession.id,
          question,
          chat_mode: chatMode,
          search_mode: selectedDocIds.length === 1 ? 'single' : 'all',
          selected_doc_ids: selectedDocIds.length ? selectedDocIds : undefined,
          use_web_search: useWebSearch || chatMode === 'web',
          model: selectedModel,
          top_k: topK,
          chat_history: baseHistory.slice(-6).map((m) => ({ role: m.role, content: m.content })),
        },
        {
          signal: controller.signal,
          onStatus: (ev) => {
            if (ev.model) accMeta = { ...accMeta, model: ev.model }
            setPipelineStatus(ev.label || '')
          },
          onCitations: (data) => {
            accMeta = { ...accMeta, ...data }
            setLiveMsg({ ...accMeta, content: accText })
          },
          onToken: (tok) => {
            accText += tok
            setLiveMsg({ ...accMeta, content: accText })
          },
          onDone: (meta) => {
            accMeta = {
              ...accMeta,
              model: meta.model || accMeta.model,
              citation_audit: meta.citation_audit,
              follow_ups: meta.follow_ups || [],
              timestamp: meta.timestamp || accMeta.timestamp,
            }
            setMessages([...baseHistory, userMsg, { ...accMeta, content: accText }])
            setLiveMsg(null)
            setPipelineStatus('')
            setStreaming(false)
          },
          onError: (detail) => {
            toast.error(detail)
            setLiveMsg(null)
            setPipelineStatus('')
            setStreaming(false)
          },
        }
      )
    } catch (err) {
      if (err?.name !== 'AbortError') {
        toast.error(err?.message || 'Streaming request failed')
        setLiveMsg(null)
        setPipelineStatus('')
        setStreaming(false)
      }
    } finally {
      abortRef.current = null
    }
  }

  const handleSaveArtifact = async (msg) => {
    if (!activeSession) return
    try {
      await createArtifact({
        session_id: activeSession.id,
        title: `Chat Note — ${new Date().toLocaleDateString()}`,
        artifact_type: 'notes',
        content: msg.content,
        citations: msg.citations || [],
      })
      const arts = await listArtifacts(activeSession.id)
      setArtifacts(arts)
      toast.success('Saved to Artifacts')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not save artifact'))
    }
  }

  const hasContent = messages.length > 0 || liveMsg

  return (
    <div className="flex-1 flex flex-col min-h-0">
      {/* Scrollable conversation */}
      <div className="flex-1 overflow-y-auto">
        {!activeSession ? (
          <div className="h-full flex flex-col items-center justify-center p-6 text-center max-w-md mx-auto">
            <h2 className="font-display text-3xl text-atelier-text mb-2">Start a research workspace</h2>
            <p className="text-sm text-atelier-muted mb-5">
              Create an isolated workspace to upload documents, ask grounded questions, and verify citations.
            </p>
            <button
              type="button"
              onClick={onNewSession}
              className="px-5 py-2.5 rounded-xl bg-atelier-accent text-atelier-accent-fg text-sm font-semibold hover:bg-atelier-accent-hover"
            >
              New workspace
            </button>
          </div>
        ) : !hasContent ? (
          <div className="h-full flex flex-col items-center justify-center px-6 py-10 max-w-2xl mx-auto text-center">
            <h1 className="font-display text-4xl text-atelier-text tracking-tight">
              What would you like to examine?
            </h1>
            <p className="text-sm text-atelier-muted mt-2 max-w-md">
              {documents.length > 0
                ? `${documents.length} source document(s) ready for hybrid retrieval and cited synthesis.`
                : 'Upload PDF, DOCX, TXT, or Markdown sources in the Library, or switch to General AI mode below.'}
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-2">
              {documents.length > 0 ? (
                [
                  'Summarize the key findings with citations',
                  'Compare the uploaded documents side by side',
                  'List limitations or risks mentioned',
                ].map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => sendQuestion(q)}
                    className="px-3.5 py-2 rounded-xl border border-atelier-border bg-atelier-elevated hover:border-atelier-accent text-xs text-atelier-text transition-colors"
                  >
                    {q}
                  </button>
                ))
              ) : (
                <button
                  type="button"
                  onClick={() => setActivePanel('library')}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-atelier-border-strong bg-atelier-elevated hover:border-atelier-accent text-xs font-medium text-atelier-text"
                >
                  <Upload size={14} className="text-atelier-accent" /> Go to Document Library
                </button>
              )}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto px-5 py-4 divide-y divide-atelier-border/40">
            {messages.map((msg, i) => (
              <Message
                key={msg.id || i}
                message={msg}
                onFollowUp={(q) => sendQuestion(q)}
                onSaveArtifact={msg.role === 'assistant' ? handleSaveArtifact : undefined}
                onRegenerate={
                  msg.role === 'assistant' && i === messages.length - 1 && !isStreaming
                    ? () => {
                        const prevUser = [...messages].reverse().find((m) => m.role === 'user')
                        if (prevUser) sendQuestion(prevUser.content, messages.slice(0, i - 1))
                      }
                    : undefined
                }
                onEditSubmit={
                  msg.role === 'user' && !isStreaming
                    ? (newText) => sendQuestion(newText, messages.slice(0, i))
                    : undefined
                }
              />
            ))}
            {liveMsg && <Message message={liveMsg} isStreaming />}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Live Pipeline Stage Indicator */}
      {isStreaming && pipelineStatus && (
        <div className="px-5 py-1.5 max-w-3xl w-full mx-auto flex items-center gap-2 text-[11px] font-mono text-atelier-accent">
          <Loader2 size={12} className="animate-spin" />
          <span>{pipelineStatus}</span>
        </div>
      )}

      {/* Composer */}
      <div className="px-4 sm:px-6 pb-5 pt-2 bg-gradient-to-t from-atelier-bg via-atelier-bg to-transparent">
        <div className="max-w-3xl mx-auto space-y-2">
          {/* Mode bar */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap gap-1" role="tablist" aria-label="Chat mode">
              {CHAT_MODES.map((m) => {
                const active = chatMode === m.id
                return (
                  <button
                    key={m.id}
                    type="button"
                    role="tab"
                    aria-selected={active}
                    onClick={() => setChatMode(m.id)}
                    className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium border transition-colors ${
                      active
                        ? 'bg-atelier-accent text-atelier-accent-fg border-atelier-accent'
                        : 'bg-atelier-elevated text-atelier-muted border-atelier-border hover:text-atelier-text'
                    }`}
                  >
                    <m.icon size={11} /> {m.label}
                  </button>
                )
              })}
            </div>
            <button
              type="button"
              onClick={() => setUseWebSearch(!useWebSearch)}
              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium border transition-colors ${
                useWebSearch
                  ? 'bg-atelier-accent-soft text-atelier-accent border-atelier-accent/40'
                  : 'bg-atelier-elevated text-atelier-subtle border-atelier-border hover:text-atelier-text'
              }`}
              title="Toggle DuckDuckGo web augmentation"
            >
              <Globe size={11} /> Web
            </button>
          </div>

          {/* Input box */}
          <div className="flex items-end gap-2.5 p-3 rounded-2xl border border-atelier-border-strong bg-atelier-elevated shadow-atelier-sm focus-within:border-atelier-accent transition-colors">
            <textarea
              value={input}
              onChange={(e) => {
                setInput(e.target.value)
                e.target.style.height = 'auto'
                e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  sendQuestion(input)
                }
              }}
              disabled={!activeSession || isStreaming}
              rows={1}
              placeholder={
                chatMode === 'general'
                  ? 'Ask a general question…'
                  : documents.length > 0
                    ? `Ask across ${selectedDocIds.length || documents.length} document(s)…`
                    : 'Upload documents or switch to General AI mode…'
              }
              className="flex-1 bg-transparent text-sm text-atelier-text placeholder-atelier-subtle resize-none outline-none leading-relaxed max-h-40 disabled:opacity-50"
            />
            {isStreaming ? (
              <button
                type="button"
                onClick={stopGeneration}
                aria-label="Stop generation"
                className="w-9 h-9 rounded-xl bg-atelier-danger text-white flex items-center justify-center flex-shrink-0 hover:opacity-90"
              >
                <Square size={14} fill="currentColor" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => sendQuestion(input)}
                disabled={!input.trim() || !activeSession}
                aria-label="Send message"
                className="w-9 h-9 rounded-xl bg-atelier-accent text-atelier-accent-fg flex items-center justify-center flex-shrink-0 hover:bg-atelier-accent-hover disabled:opacity-35 transition-colors"
              >
                <Send size={15} />
              </button>
            )}
          </div>
          <div className="flex items-center justify-between px-1 text-[10px] text-atelier-subtle">
            <span>Enter to send · Shift+Enter for newline · Ctrl/⌘K for commands</span>
            <span className="font-mono">{selectedModel || 'Model unavailable'}</span>
          </div>
        </div>
      </div>
    </div>
  )
}
