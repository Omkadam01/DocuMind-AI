import React, { useEffect, useState } from 'react'
import { PanelLeft, Maximize2, Minimize2, FileText, Command } from 'lucide-react'
import toast from 'react-hot-toast'
import { useStore } from './lib/store'
import {
  getStoredToken, setStoredToken, fetchMe, listSessions, createSession,
  getMessages, getDocuments, listArtifacts, createDemoWorkspace, fetchModels,
  apiErrorMessage,
} from './lib/api'
import ErrorBoundary from './components/ErrorBoundary'
import BackendStatusBanner from './components/BackendStatusBanner'
import LandingPage from './components/LandingPage'
import AuthModal from './components/AuthModal'
import CommandPalette from './components/CommandPalette'
import Sidebar from './components/Sidebar'
import ChatArea from './components/ChatArea'
import DocumentLibrary from './components/DocumentLibrary'
import ResearchStudio from './components/ResearchStudio'
import StudyStudio from './components/StudyStudio'
import ArtifactsView from './components/ArtifactsView'
import SettingsView from './components/SettingsView'
import EvidenceInspector from './components/EvidenceInspector'

function WorkspaceShell() {
  const {
    view, setView, activePanel, setActivePanel,
    sidebarOpen, setSidebarOpen, focusMode, setFocusMode,
    setUser, setAuthModalOpen, sessions, setSessions,
    activeSession, setActiveSession, setMessages, setDocuments,
    setArtifacts, documents, setModels, setLlmConfigured,
    setSelectedModel, setCommandOpen,
  } = useStore()
  const [demoLoading, setDemoLoading] = useState(false)

  useEffect(() => {
    fetchModels()
      .then((m) => {
        setModels(m.models || [])
        setLlmConfigured(Boolean(m.llm_configured))
        if (m.default_model) setSelectedModel(m.default_model)
      })
      .catch(() => {})

    const token = getStoredToken()
    if (token) {
      fetchMe()
        .then(async (u) => {
          setUser(u)
          await hydrateSessions()
        })
        .catch(() => {
          setStoredToken(null)
        })
    }
  }, [])

  const hydrateSessions = async () => {
    const list = await listSessions()
    setSessions(list)
    if (list.length > 0) {
      const first = list[0]
      setActiveSession(first)
      const [msgs, docs, arts] = await Promise.all([
        getMessages(first.id),
        getDocuments(first.id),
        listArtifacts(first.id),
      ])
      setMessages(msgs)
      setDocuments(docs)
      setArtifacts(arts)
    }
  }

  const handleNewSession = async () => {
    try {
      const name = `Workspace ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`
      const sess = await createSession({ name })
      const updated = await listSessions()
      setSessions(updated)
      setActiveSession(sess)
      setMessages([])
      setDocuments([])
      setArtifacts([])
      setActivePanel('chat')
      toast.success('New workspace created')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not create workspace'))
    }
  }

  const handleStart = () => {
    if (getStoredToken()) {
      setView('workspace')
      if (!sessions.length) hydrateSessions().catch(() => {})
    } else {
      setAuthModalOpen(true)
    }
  }

  const handleTryDemo = async () => {
    setDemoLoading(true)
    try {
      const data = await createDemoWorkspace()
      setStoredToken(data.token)
      setUser(data.user)
      setSessions([data.session])
      setActiveSession(data.session)
      const [msgs, docs, arts, updatedSessions] = await Promise.all([
        getMessages(data.session.id),
        getDocuments(data.session.id),
        listArtifacts(data.session.id),
        listSessions(),
      ])
      setSessions(updatedSessions)
      setMessages(msgs)
      setDocuments(docs)
      setArtifacts(arts)
      setActivePanel('chat')
      setView('workspace')
      toast.success('Sample workspace ready with 2 real indexed PDFs')
    } catch (err) {
      toast.error(apiErrorMessage(err, 'Could not launch sample workspace. Is the backend running?'))
    } finally {
      setDemoLoading(false)
    }
  }

  if (view === 'landing') {
    return (
      <>
        <BackendStatusBanner />
        <LandingPage onStart={handleStart} onTryDemo={handleTryDemo} demoLoading={demoLoading} />
        <AuthModal onAuthenticated={() => hydrateSessions().then(() => handleNewSessionIfEmpty())} />
      </>
    )
  }

  const handleNewSessionIfEmpty = async () => {
    const list = await listSessions()
    if (!list.length) await handleNewSession()
  }

  return (
    <div className="h-screen w-screen overflow-hidden flex bg-atelier-bg text-atelier-text">
      {/* Desktop Sidebar */}
      {sidebarOpen && !focusMode && (
        <div className="hidden md:flex h-full">
          <Sidebar onNewSession={handleNewSession} />
        </div>
      )}

      {/* Mobile Sidebar Drawer */}
      {sidebarOpen && !focusMode && (
        <div
          className="fixed inset-0 z-40 flex md:hidden bg-black/45 backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        >
          <div className="h-full" onClick={(e) => e.stopPropagation()}>
            <Sidebar
              onNewSession={() => {
                handleNewSession()
                setSidebarOpen(false)
              }}
              onSelectSession={() => setSidebarOpen(false)}
            />
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 h-full">
        {/* Top bar */}
        <header className="h-14 px-4 border-b border-atelier-border bg-atelier-bg flex items-center justify-between gap-3 flex-shrink-0">
          <div className="flex items-center gap-2.5 min-w-0">
            {(!sidebarOpen || focusMode) && (
              <button
                type="button"
                onClick={() => {
                  setFocusMode(false)
                  setSidebarOpen(true)
                }}
                aria-label="Open sidebar"
                className="p-1.5 rounded-lg text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
              >
                <PanelLeft size={16} />
              </button>
            )}
            <button
              type="button"
              onClick={() => setView('landing')}
              className="text-xs font-medium text-atelier-subtle hover:text-atelier-text hidden sm:inline"
            >
              Overview
            </button>
            <span className="text-atelier-border hidden sm:inline">/</span>
            <span className="text-sm font-semibold text-atelier-text truncate">
              {activeSession?.name || 'DocuMind AI'}
            </span>
            {activeSession?.is_demo && (
              <span className="px-2 py-0.5 rounded-full bg-atelier-amber-soft text-atelier-amber text-[10px] font-semibold">
                Demo
              </span>
            )}
          </div>
          <div className="flex items-center gap-1.5">
            {documents.length > 0 && (
              <button
                type="button"
                onClick={() => setActivePanel('library')}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-atelier-surface border border-atelier-border text-[11px] font-medium text-atelier-muted hover:text-atelier-text whitespace-nowrap flex-shrink-0"
              >
                <FileText size={12} className="text-atelier-accent" />
                {documents.length} source{documents.length > 1 ? 's' : ''}
              </button>
            )}
            <button
              type="button"
              onClick={() => setCommandOpen(true)}
              aria-label="Open command palette"
              className="p-1.5 rounded-lg text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
            >
              <Command size={15} />
            </button>
            <button
              type="button"
              onClick={() => setFocusMode(!focusMode)}
              aria-label={focusMode ? 'Exit focus mode' : 'Enter focus mode'}
              className="p-1.5 rounded-lg text-atelier-muted hover:text-atelier-text hover:bg-atelier-surface"
            >
              {focusMode ? <Minimize2 size={15} /> : <Maximize2 size={15} />}
            </button>
          </div>
        </header>

        <BackendStatusBanner />

        {/* Panel + Evidence Inspector */}
        <div className="flex-1 flex min-h-0 overflow-hidden">
          {activePanel === 'chat' && <ChatArea onNewSession={handleNewSession} />}
          {activePanel === 'library' && <DocumentLibrary />}
          {activePanel === 'research' && <ResearchStudio />}
          {activePanel === 'study' && <StudyStudio />}
          {activePanel === 'artifacts' && <ArtifactsView />}
          {activePanel === 'settings' && <SettingsView />}
          <EvidenceInspector />
        </div>
      </div>

      <AuthModal onAuthenticated={hydrateSessions} />
      <CommandPalette onNewSession={handleNewSession} />
    </div>
  )
}

export default function App() {
  return (
    <ErrorBoundary>
      <WorkspaceShell />
    </ErrorBoundary>
  )
}
