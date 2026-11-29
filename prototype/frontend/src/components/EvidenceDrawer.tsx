import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { useApi } from '../hooks/useApi'
import type { Evidence } from '../types/api'
import { Async, DiagChip, PriorityChip } from './ui'
import { inr, num, pct, signed } from '../utils/format'

const Ctx = createContext<(id: string) => void>(() => {})
export const useEvidence = () => useContext(Ctx)

export function EvidenceProvider({ children }: { children: ReactNode }) {
  const [id, setId] = useState<string | null>(null)
  useEffect(() => { const k = (e: KeyboardEvent) => e.key === 'Escape' && setId(null); window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k) }, [])
  return <Ctx.Provider value={setId}>{children}{id && <Drawer id={id} onClose={() => setId(null)} />}</Ctx.Provider>
}

function Drawer({ id, onClose }: { id: string; onClose: () => void }) {
  const s = useApi<Evidence>(`/evidence/${id}`)
  return <><div className="scrim" onClick={onClose} />
    <aside className="drawer" role="dialog" aria-modal="true" aria-label="Evidence explorer">
      <div style={{ display: 'flex', justifyContent: 'space-between' }}><div className="eyebrow">Evidence explorer</div><button className="btn sm ghost" onClick={onClose} autoFocus>Close ✕</button></div>
      <Async s={s} what="evidence">{d => { const r = d.recommendation; return <>
        <h2 style={{ margin: '8px 0' }}>{r.origin} → {r.destination}</h2>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 12 }}><DiagChip d={r.diagnosis} /><PriorityChip p={r.priority} /><span className="chip mute">{r.date}</span></div>
        <h3>Evidence trail</h3>
        <ol className="trail" style={{ marginTop: 10 }}>{d.trail.map(t => <li key={t.level}><b>{t.level}</b><span>{t.detail}</span></li>)}</ol>
        <h3 style={{ margin: '14px 0 6px' }}>Signals vs historical benchmark</h3>
        <div className="tblwrap"><table><thead><tr><th>Metric</th><th className="r">Forecast</th><th className="r">Benchmark</th><th className="r">Gap</th><th>Reading</th></tr></thead><tbody>
          <tr><td>Demand (seats)</td><td className="r num">{num(r.metrics.forecast_demand, 1)}</td><td className="r num">{num(r.benchmark.demand, 1)}</td><td className="r num">{signed(r.gaps.demand_pct)}</td><td>{r.gap_categories.demand}</td></tr>
          <tr><td>Occupancy</td><td className="r num">{pct(r.metrics.occupancy)}</td><td className="r num">{pct(r.benchmark.occupancy)}</td><td className="r num">{signed(r.gaps.occupancy_pts, 1, 'pp')}</td><td>{r.gap_categories.occupancy}</td></tr>
          <tr><td>Cancellation</td><td className="r num">{pct(r.metrics.cancellation_rate)}</td><td className="r num">{pct(r.benchmark.cancellation_rate)}</td><td className="r num">{signed(r.gaps.cancellation_pts, 1, 'pp')}</td><td>{r.gap_categories.cancellation}</td></tr>
          <tr><td>Revenue</td><td className="r num">{inr(r.metrics.revenue)}</td><td className="r num">{inr(r.benchmark.revenue)}</td><td className="r num">{signed(r.gaps.revenue_pct)}</td><td>{r.gap_categories.revenue}</td></tr></tbody></table></div>
        <h3 style={{ margin: '14px 0 6px' }}>Scenario assumptions</h3>
        <p className="notice">Assumptions from the analytics notebook, not learned causal effects. {r.scenario.assumptions ? `${r.action}: demand lift ${(r.scenario.assumptions.demand_lift * 100).toFixed(0)}%, cancellation reduction ${(r.scenario.assumptions.cancellation_reduction * 100).toFixed(0)}%.` : ''}</p>
        <h3 style={{ margin: '14px 0 6px' }}>Provenance</h3>
        <table><tbody><tr><td>Demand model</td><td>{d.model_source.demand ?? 'n/a'}</td></tr><tr><td>Cancellation / revenue</td><td>{d.model_source.cancellation} / {d.model_source.revenue}</td></tr>
          <tr><td>Prediction date</td><td>{d.prediction_date}</td></tr><tr><td>Data timestamp</td><td>{d.data_timestamp}</td></tr></tbody></table>
        <p className="notice">Only aggregated route-level values are shown. No passenger, booking or transaction records are exposed.</p></> }}</Async>
    </aside></>
}
