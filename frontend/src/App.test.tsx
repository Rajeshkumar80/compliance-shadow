import { describe, it, expect, vi, beforeEach } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import App from './App'
import { SeverityBadge } from './components/SeverityBadge'

function mockFetch() {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.includes('/rules')) {
        return {
          ok: true,
          json: async () => ({ items: [], total: 0, limit: 100, offset: 0 }),
        }
      }
      if (url.includes('/findings')) {
        return {
          ok: true,
          json: async () => ({ items: [], total: 0, limit: 100, offset: 0 }),
        }
      }
      return {
        ok: true,
        json: async () => ({
          check_id: 'check-1',
          filename: 'policy.txt',
          character_count: 10,
          rules_considered: 3,
          findings: [],
          requires_human_review: true,
          disclaimer: 'Automated screening only.',
        }),
      }
    }),
  )
}

describe('App', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    mockFetch()
  })

  it('renders the sidebar navigation and disclaimer footer', () => {
    render(<App />)
    expect(screen.getByText('Compliance Shadow')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Rules/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Analyse document/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Scan repo/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Review/ })).toBeInTheDocument()
    expect(screen.getByText('Machine-generated. Not legal advice.')).toBeInTheDocument()
  })

  it('moves through the three-step upload wizard', async () => {
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: /Analyse document/ }))

    expect(screen.getByText(/Step 1 · Choose a policy file/)).toBeInTheDocument()
    const input = screen.getByLabelText(/Choose a policy file/)
    const file = new File(['A policy document'], 'policy.txt', { type: 'text/plain' })
    fireEvent.change(input, { target: { files: [file] } })
    fireEvent.click(screen.getByRole('button', { name: 'Continue' }))

    expect(await screen.findByText(/Step 2 · Confirm/)).toBeInTheDocument()
    expect(screen.getByText('policy.txt')).toBeInTheDocument()
  })

  it('labels severity with colour text, not colour alone', () => {
    render(<SeverityBadge severity="high" />)
    expect(screen.getByText('High')).toBeInTheDocument()
    expect(screen.getByText('severity')).toBeInTheDocument()
  })
})
