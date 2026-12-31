import React from 'react'
import { AlertTriangle, RefreshCw } from 'lucide-react'

export default class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'An unexpected interface error occurred.' }
  }

  componentDidCatch(error) {
    // Intentionally omit document contents from logs
    console.error('DocuMind UI error boundary:', error?.name)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-atelier-bg text-atelier-text p-6">
          <div className="max-w-md w-full rounded-2xl border border-atelier-border bg-atelier-elevated p-6 shadow-atelier text-center">
            <AlertTriangle className="w-8 h-8 text-atelier-danger mx-auto mb-3" />
            <h1 className="font-display text-2xl mb-1.5">Something went wrong</h1>
            <p className="text-sm text-atelier-muted mb-5">{this.state.message}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-atelier-accent text-atelier-accent-fg text-sm font-medium hover:bg-atelier-accent-hover transition-colors"
            >
              <RefreshCw size={14} /> Reload Workspace
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
