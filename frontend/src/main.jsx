import React from 'react'
import ReactDOM from 'react-dom/client'
import { Toaster } from 'react-hot-toast'
import App from './App.jsx'
import { applyThemeClass } from './lib/store'
import './index.css'

// Apply saved theme immediately to prevent flash of wrong theme
try {
  applyThemeClass(localStorage.getItem('documind_theme') || 'light')
} catch {
  applyThemeClass('light')
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
    <Toaster
      position="bottom-right"
      toastOptions={{
        duration: 3500,
        style: {
          background: 'var(--surface-elevated)',
          color: 'var(--text)',
          border: '1px solid var(--border)',
          fontSize: '12px',
          borderRadius: '10px',
        },
      }}
    />
  </React.StrictMode>
)
