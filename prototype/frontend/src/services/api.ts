import type { ScenarioResult, Explain, Recommendation } from '../types/api'

const BASE = import.meta.env.VITE_API_BASE ?? ''
export class ApiError extends Error { status: number; constructor(status: number, msg: string) { super(msg); this.status = status } }

type Bundle = Record<string, unknown>
let demoBundle: Bundle | null = null
const DEMO_KEY = 'suhara.demo'
/* VITE_STATIC_DEMO=1: static hosting (e.g. GitHub Pages) with no backend — always serve the synthetic demo bundle */
export const STATIC_DEMO = import.meta.env.VITE_STATIC_DEMO === '1'
export const isDemoForced = () => { if (STATIC_DEMO) return true; try { return localStorage.getItem(DEMO_KEY) === '1' } catch { return false } }
export const setDemoForced = (v: boolean) => { try { if (v) localStorage.setItem(DEMO_KEY, '1'); else localStorage.removeItem(DEMO_KEY) } catch { /* storage unavailable */ } }

async function loadBundle(): Promise<Bundle> {
  if (!demoBundle) {
    const r = await fetch(`${import.meta.env.BASE_URL}demo/bundle.json`)
    if (!r.ok) throw new ApiError(r.status, 'Demo data unavailable')
    demoBundle = await r.json()
  }
  return demoBundle as Bundle
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try { res = await fetch(`${BASE}/api${path}`, { ...init, headers: { 'Content-Type': 'application/json' } }) }
  catch { throw new ApiError(0, 'Backend connection lost') }
  if (!res.ok) {
    let d: unknown = 'Request failed'
    try { d = (await res.json()).detail ?? d } catch { if (res.status >= 500) throw new ApiError(0, 'Backend connection lost') /* proxy error, no API body */ }
    throw new ApiError(res.status, typeof d === 'string' ? d : 'Request validation failed')
  }
  return res.json()
}

export async function get<T>(path: string): Promise<T> {
  if (isDemoForced()) {
    const b = await loadBundle()
    const key = path.startsWith('/recommendations?') ? '/recommendations' : path.startsWith('/diagnosis?') ? '/diagnosis' : path.startsWith('/forecast?') ? '/forecast' : path
    if (!(key in b)) throw new ApiError(404, 'Not available in demo data')
    return b[key] as T
  }
  return request<T>(path)
}

/* Client-side scenario used ONLY in forced demo mode (same formula as backend rules.py) */
const ASSUME: Record<string, [number, number]> = {
  'Targeted Promotion': [0.10, 0], 'Agent / Channel Activation': [0.08, 0], 'Cancellation Intervention': [0, 0.20],
  'Capacity / Service Planning': [0, 0], 'Maintain Current Strategy': [0, 0],
}
const state = (o: number | null) => o == null ? 'Unknown' : o < 50 ? 'Under-utilization' : o < 75 ? 'Moderate Utilization' : o < 90 ? 'High Utilization' : 'Capacity Pressure'
const DEMO = { mode: 'DEMO' as const, data_label: 'DEMO MODE — SYNTHETIC DATA' }

async function demoRec(rid: string): Promise<Recommendation> {
  const b = await loadBundle()
  return (b[`/recommendations/${rid}`] as { recommendation: Recommendation }).recommendation
}

export async function runScenario(rid: string, action: string, custom?: { demand_lift: number; cancellation_reduction: number }): Promise<ScenarioResult> {
  if (!isDemoForced()) return request<ScenarioResult>('/scenario', { method: 'POST', body: JSON.stringify({ recommendation_id: rid, action, ...custom }) })
  const r = await demoRec(rid)
  const [dl0, cr0] = ASSUME[action]; const dl = custom?.demand_lift ?? dl0; const cr = custom?.cancellation_reduction ?? cr0
  const m = r.metrics; const dem = (m.forecast_demand ?? 0) * (1 + dl)
  const can = Math.min(Math.max((m.cancellation_rate ?? 0) * (1 - cr), 0), 100)
  const act = dem * (1 - can / 100); const cap = m.estimated_capacity ?? 0; const occ = cap > 0 ? act / cap * 100 : null
  const rev = (m.active_seats ?? 0) > 0 ? (m.revenue ?? 0) * (act / (m.active_seats as number)) : (m.revenue ?? 0)
  return {
    ...DEMO, recommendation_id: rid, service: r.service, date: r.date, action,
    assumptions: { demand_lift: dl, cancellation_reduction: cr, custom: !!custom },
    base: { demand: m.forecast_demand ?? 0, active_seats: m.active_seats ?? 0, occupancy: m.occupancy ?? 0, cancellation_rate: m.cancellation_rate ?? 0, revenue: m.revenue ?? 0, business_state: r.business_state, diagnosis: r.diagnosis },
    scenario: { demand: dem, active_seats: act, occupancy: occ, cancellation_rate: can, revenue: rev, business_state: state(occ), diagnosis: 'Computed by the backend only' },
    change: { occupancy_pts: occ == null ? null : occ - (m.occupancy ?? 0), revenue: rev - (m.revenue ?? 0), revenue_pct: m.revenue ? (rev - m.revenue) / m.revenue * 100 : null },
    exceeds_capacity: occ != null && occ > 100, label: 'Scenario estimate based on assumptions — not a guaranteed outcome.',
  }
}

export async function explain(rid: string, question?: string): Promise<Explain> {
  if (!isDemoForced()) return request<Explain>(`/recommendations/${rid}/explain`, { method: 'POST', body: JSON.stringify({ question: question || null }) })
  const r = await demoRec(rid)
  return { ...DEMO, recommendation_id: rid, provider: 'rules', status: 'Rule engine', consistency: 'Aligned', unsupported_numbers: [], note: null, question_blocked: false,
    explanation: { business_situation: `${r.service} on ${r.date}: ${r.diagnosis}.`, primary_reason: r.root_cause, recommendation: r.action, why: r.narrative, avoid: r.dont,
      key_evidence: [`Demand gap ${r.gaps.demand_pct}%`, `Occupancy ${r.metrics.occupancy}%`], confidence: r.confidence_band, scenario_note: 'Scenario estimate based on assumptions.' } }
}

export async function recordDecision(rid: string, decision: 'accepted' | 'dismissed'): Promise<{ notice: string }> {
  if (isDemoForced()) {
    try { const d = JSON.parse(localStorage.getItem('suhara.decisions') ?? '{}'); d[rid] = { decision, at: new Date().toISOString() }; localStorage.setItem('suhara.decisions', JSON.stringify(d)) } catch { /* ignore */ }
    return { notice: 'Analytical record only (stored in this browser, demo mode).' }
  }
  return request<{ notice: string }>('/decisions', { method: 'POST', body: JSON.stringify({ recommendation_id: rid, decision }) })
}
