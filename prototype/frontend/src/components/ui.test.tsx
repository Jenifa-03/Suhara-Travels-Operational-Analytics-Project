import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { DataBadge, DiagChip, ErrorState, PriorityChip } from './ui'
import { ApiError, get, runScenario, setDemoForced } from '../services/api'

describe('status components never rely on colour alone', () => {
  it('renders diagnosis with icon and text', () => { render(<DiagChip d="Capacity Pressure" />); expect(screen.getByText(/Capacity Pressure/)).toBeInTheDocument() })
  it('renders priority text', () => { render(<PriorityChip p="High Priority" />); expect(screen.getByText(/HIGH PRIORITY/)).toBeInTheDocument() })
  it('labels demo data explicitly', () => { render(<DataBadge d={{ mode: 'DEMO', data_label: 'x' }} />); expect(screen.getByText(/DEMO MODE/)).toBeInTheDocument() })
  it('labels live data explicitly', () => { render(<DataBadge d={{ mode: 'LIVE', data_label: 'x' }} />); expect(screen.getByText(/LIVE ANALYTICS/)).toBeInTheDocument() })
})

describe('API failure states', () => {
  it('shows connection-lost state with demo option', () => {
    render(<ErrorState error={new ApiError(0, 'Backend connection lost')} what="routes" />)
    expect(screen.getByRole('alert')).toHaveTextContent('Backend connection lost'); expect(screen.getByText(/Open DEMO MODE/)).toBeInTheDocument()
  })
  it('shows a named error for HTTP failures', () => {
    render(<ErrorState error={new ApiError(404, 'Recommendation not found')} what="the recommendation" />)
    expect(screen.getByRole('alert')).toHaveTextContent('Unable to load the recommendation.')
  })
  it('maps a network failure to ApiError(0)', async () => {
    setDemoForced(false); vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('down')))
    await expect(get('/overview')).rejects.toMatchObject({ status: 0 })
  })
  it('maps an empty 5xx proxy response to connection lost', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 500, json: () => Promise.reject(new Error('empty')) }))
    await expect(get('/overview')).rejects.toMatchObject({ status: 0 })
  })
  it('surfaces validation errors from scenario calls', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422, json: () => Promise.resolve({ detail: [{ msg: 'bad' }] }) }))
    await expect(runScenario('x', 'Targeted Promotion')).rejects.toMatchObject({ status: 422 })
  })
})
