import type { ReactNode } from 'react'
import { ApiError, setDemoForced } from '../services/api'
import type { Recommendation, Labelled } from '../types/api'
import { diagIcon, diagTone, num, pct, priorityIcon, signed } from '../utils/format'

export const Chip = ({ tone = 'mute', children, title }: { tone?: 'bad' | 'warn' | 'good' | 'info' | 'mute'; children: ReactNode; title?: string }) => <span className={`chip ${tone}`} title={title}>{children}</span>
export const DiagChip = ({ d }: { d: string }) => <Chip tone={diagTone(d)}><span aria-hidden>{diagIcon(d)}</span>{d}</Chip>
export const PriorityChip = ({ p }: { p: string }) => <Chip tone={p === 'High Priority' ? 'bad' : p === 'Medium Priority' ? 'warn' : p === 'Low Priority' ? 'info' : 'mute'}><span aria-hidden>{priorityIcon[p]}</span>{p.toUpperCase()}</Chip>
export const DataBadge = ({ d }: { d?: Labelled | null }) => d ? <span className={`badge ${d.mode === 'LIVE' ? 'live' : 'demo'}`} title={d.data_label}>{d.mode === 'LIVE' ? '● LIVE ANALYTICS' : '◐ DEMO MODE · SYNTHETIC'}</span> : null

export function Card({ title, note, children, className = '' }: { title?: ReactNode; note?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{title && <header><h3 className="q">{title}</h3>{note && <span>{note}</span>}</header>}{children}</section>
}
export function Kpi({ label, value, sub, onClick }: { label: string; value: ReactNode; sub?: ReactNode; onClick?: () => void }) {
  const inner = <><div className="lbl">{label}</div><div className="val">{value}</div><div className="sub">{sub}</div></>
  return onClick ? <button className="card kpi" style={{ textAlign: 'left' }} onClick={onClick}>{inner}</button> : <div className="card kpi">{inner}</div>
}
export const Skeleton = ({ h = 120 }: { h?: number }) => <div className="skel" style={{ height: h }} aria-busy="true" aria-label="Loading" />
export function Loading() { return <div className="grid g4" role="status"><Skeleton h={90} /><Skeleton h={90} /><Skeleton h={90} /><Skeleton h={90} /><div style={{ gridColumn: '1/-1' }}><Skeleton h={280} /></div></div> }
export function ErrorState({ error, what, retry }: { error: ApiError; what: string; retry?: () => void }) {
  const lost = error.status === 0
  return <div className="state err" role="alert"><h3>{lost ? 'Backend connection lost' : `Unable to load ${what}.`}</h3>
    <p>{lost ? 'The analytics API is not reachable. Start the backend, or explore the interface with clearly-labelled synthetic demo data.' : error.message}</p>
    <div style={{ display: 'flex', gap: 8, justifyContent: 'center' }}>{retry && <button className="btn ghost" onClick={retry}>Retry</button>}
      {lost && <button className="btn amber" onClick={() => { setDemoForced(true); location.reload() }}>Open DEMO MODE (synthetic)</button>}</div></div>
}
export const Empty = ({ children }: { children: ReactNode }) => <div className="state">{children}</div>
export function Async<T extends Labelled>({ s, what, children }: { s: { data: T | null; error: ApiError | null; loading: boolean; reload: () => void }; what: string; children: (d: T) => ReactNode }) {
  if (s.loading && !s.data) return <Loading />
  if (s.error) return <ErrorState error={s.error} what={what} retry={s.reload} />
  return s.data ? <>{children(s.data)}</> : null
}
export function Page({ eyebrow, title, lede, badge, children }: { eyebrow: string; title: string; lede?: ReactNode; badge?: Labelled | null; children: ReactNode }) {
  return <div className="page"><div style={{ display: 'flex', justifyContent: 'space-between', gap: 12 }}><div className="eyebrow">{eyebrow}</div><DataBadge d={badge} /></div><h1>{title}</h1>{lede && <p className="lede">{lede}</p>}{children}</div>
}
export const Meter = ({ v, label }: { v: number | null; label: string }) => <div className="meter" role="meter" aria-valuenow={v ?? 0} aria-valuemin={0} aria-valuemax={100} aria-label={label}><i style={{ width: `${Math.min(v ?? 0, 100)}%` }} /></div>
export const Scenario = () => <span className="chip info" title="Based on stated assumptions, not learned causal effects">SCENARIO ESTIMATE</span>

export function GapDot({ label, value, cat }: { label: string; value: string; cat: string }) {
  const bad = /Below|Significantly Below/.test(cat) && label !== 'Cancel'; const canBad = label === 'Cancel' && /Above/.test(cat)
  const t = (bad || canBad) ? 'bad' : /Near/.test(cat) ? 'mute' : 'good'
  return <Chip tone={t as 'bad'} title={cat}>{label} {value}</Chip>
}

export function RouteHealth({ r }: { r: Recommendation | { gaps: Recommendation['gaps']; gap_categories: Recommendation['gap_categories'] } }) {
  const g = r.gaps, c = r.gap_categories
  return <div className="dots" aria-label="Route health by metric">
    <GapDot label="Demand" value={signed(g.demand_pct)} cat={c.demand} /><GapDot label="Occ" value={signed(g.occupancy_pts, 1, 'pp')} cat={c.occupancy} />
    <GapDot label="Rev" value={signed(g.revenue_pct)} cat={c.revenue} /><GapDot label="Cancel" value={signed(g.cancellation_pts, 1, 'pp')} cat={c.cancellation} /></div>
}

export function DecisionCard({ r, onEvidence, onWhatIf, onAccept, onDismiss, onOpen }: { r: Recommendation; onEvidence: () => void; onWhatIf: () => void; onAccept?: () => void; onDismiss?: () => void; onOpen?: () => void }) {
  const rank = { 'High Priority': 3, 'Medium Priority': 2, 'Low Priority': 1, Monitor: 0 }[r.priority]
  return <article className={`card dcard p${rank}`} aria-label={`${r.origin} to ${r.destination} ${r.diagnosis}`}>
    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8, flexWrap: 'wrap' }}><PriorityChip p={r.priority} /><span className="mono" style={{ fontSize: 12, color: 'var(--muted)' }}>{r.date}</span></div>
    <div className="route">{r.origin} → {r.destination}</div>
    <div><DiagChip d={r.diagnosis} /> <span style={{ color: 'var(--muted)', fontSize: 12.5 }}>Recommended:</span> <b>{r.action}</b></div>
    <div className="ev"><span>Demand <b>{signed(r.gaps.demand_pct)}</b> vs benchmark</span><span>Occupancy <b>{pct(r.metrics.occupancy)}</b></span><span>Revenue gap <b>{signed(r.gaps.revenue_pct)}</b></span></div>
    <div style={{ display: 'flex', gap: 14, alignItems: 'center', flexWrap: 'wrap', fontSize: 12.5 }}>
      <span>Actionability <b className="mono">{num(r.actionability, 0)}</b>/100</span><Meter v={r.actionability} label="Actionability" />
      <span>Confidence <b>{r.confidence_band}</b></span>{r.decision && <Chip tone={r.decision.decision === 'accepted' ? 'good' : 'mute'}>{r.decision.decision.toUpperCase()} · analytical record</Chip>}</div>
    <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
      <button className="btn sm ghost" onClick={onEvidence}>View evidence</button><button className="btn sm ghost" onClick={onWhatIf}>Run what-if</button>
      {onAccept && <button className="btn sm" onClick={onAccept}>Accept</button>}{onDismiss && <button className="btn sm ghost" onClick={onDismiss}>Dismiss</button>}
      {onOpen && <button className="btn sm ghost" onClick={onOpen}>Details</button>}</div>
  </article>
}
