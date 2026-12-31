import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import LandingPage from './components/LandingPage'
import Message from './components/Message'
import BrandLogo from './components/BrandLogo'
import { useStore } from './lib/store'

describe('DocuMind AI v3.0.0 Frontend', () => {
  it('renders custom BrandLogo with title', () => {
    render(<BrandLogo size={28} subtitle="v3.0 Atelier" />)
    expect(screen.getByText(/DocuMind/i)).toBeInTheDocument()
    expect(screen.getByText(/v3\.0 Atelier/i)).toBeInTheDocument()
  })

  it('renders LandingPage CTA buttons and triggers theme toggle', () => {
    const onStart = vi.fn()
    const onDemo = vi.fn()
    render(<LandingPage onStart={onStart} onTryDemo={onDemo} demoLoading={false} />)

    expect(screen.getByText(/Turn information into/i)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Try sample workspace/i }))
    expect(onDemo).toHaveBeenCalledTimes(1)

    fireEvent.click(screen.getByRole('button', { name: /Start using DocuMind/i }))
    expect(onStart).toHaveBeenCalledTimes(1)

    const toggle = screen.getByRole('button', { name: /Toggle theme/i })
    const prev = useStore.getState().theme
    fireEvent.click(toggle)
    expect(useStore.getState().theme).not.toBe(prev)
  })

  it.each(['[C1]', '【C1】'])('opens Evidence Inspector for an inline %s citation', (citation) => {
    const msg = {
      role: 'assistant',
      content: `Hybrid retrieval uses RRF ${citation} to combine rankings.`,
      citations: [
        {
          id: 'C1',
          kind: 'document',
          document_id: 'doc-1',
          filename: 'rag_brief.pdf',
          page_number: 2,
          snippet: 'Reciprocal Rank Fusion combines ranked lists.',
          full_text: 'Reciprocal Rank Fusion combines ranked lists.',
        },
      ],
      retrieval_mode: 'hybrid-rrf',
      model: 'openai/gpt-oss-120b',
    }
    const { unmount } = render(<Message message={msg} />)

    const pill = screen.getByRole('button', { name: /C1·p2/i })
    fireEvent.click(pill)
    expect(useStore.getState().inspectorOpen).toBe(true)
    expect(useStore.getState().inspectorCitation?.id).toBe('C1')
    unmount()
    useStore.getState().closeInspector()
  })
})
