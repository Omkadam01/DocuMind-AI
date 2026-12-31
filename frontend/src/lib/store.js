import { create } from 'zustand'

const THEME_KEY = 'documind_theme'

const initialTheme = () => {
  try {
    return localStorage.getItem(THEME_KEY) || 'light'
  } catch {
    return 'light'
  }
}

export const applyThemeClass = (theme) => {
  const root = document.documentElement
  const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches
  const isDark = theme === 'dark' || (theme === 'system' && prefersDark)
  root.classList.toggle('dark', isDark)
}

export const useStore = create((set) => ({
  // View & navigation
  view: 'landing', // landing | workspace
  setView: (view) => set({ view }),
  activePanel: 'chat', // chat | library | research | study | artifacts | settings
  setActivePanel: (activePanel) => set({ activePanel }),

  // Theme
  theme: initialTheme(),
  setTheme: (theme) => {
    try {
      localStorage.setItem(THEME_KEY, theme)
    } catch {
      // ignore
    }
    applyThemeClass(theme)
    set({ theme })
  },

  // Auth
  user: null,
  setUser: (user) => set({ user }),
  authModalOpen: false,
  setAuthModalOpen: (authModalOpen) => set({ authModalOpen }),

  // Sessions
  sessions: [],
  activeSession: null,
  setSessions: (sessions) => set({ sessions }),
  setActiveSession: (activeSession) => set({ activeSession }),

  // Messages
  messages: [],
  setMessages: (messages) => set({ messages }),
  addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),

  // Documents
  documents: [],
  setDocuments: (documents) => set({ documents }),
  selectedDocIds: [],
  setSelectedDocIds: (selectedDocIds) => set({ selectedDocIds }),

  // Artifacts
  artifacts: [],
  setArtifacts: (artifacts) => set({ artifacts }),

  // Evidence Inspector
  inspectorOpen: false,
  inspectorCitation: null,
  inspectorWidth: 380,
  openInspector: (citation) => set({ inspectorOpen: true, inspectorCitation: citation }),
  closeInspector: () => set({ inspectorOpen: false }),
  setInspectorWidth: (inspectorWidth) => set({ inspectorWidth: Math.max(300, Math.min(640, inspectorWidth)) }),

  // UI chrome
  sidebarOpen: typeof window !== 'undefined' ? window.innerWidth >= 768 : true,
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
  focusMode: false,
  setFocusMode: (focusMode) => set({ focusMode }),
  commandOpen: false,
  setCommandOpen: (commandOpen) => set({ commandOpen }),

  // Chat & retrieval controls
  chatMode: 'document', // document | general | web | comparative | research
  setChatMode: (chatMode) => set({ chatMode }),
  useWebSearch: false,
  setUseWebSearch: (useWebSearch) => set({ useWebSearch }),
  selectedModel: 'llama-3.3-70b-versatile',
  setSelectedModel: (selectedModel) => set({ selectedModel }),
  models: [],
  setModels: (models) => set({ models }),
  llmConfigured: false,
  setLlmConfigured: (llmConfigured) => set({ llmConfigured }),
  topK: 8,
  setTopK: (topK) => set({ topK }),

  // Streaming state
  isStreaming: false,
  setStreaming: (isStreaming) => set({ isStreaming }),
}))
