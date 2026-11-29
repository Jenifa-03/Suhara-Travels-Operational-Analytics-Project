import { useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useEvidence } from '../components/EvidenceDrawer'
import { Async, Card, Chip, DecisionCard, DiagChip, Page, PriorityChip } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import { explain, recordDecision } from '../services/api'
import type { Explain, RecDetail, RecList, Recommendation } from '../types/api'
import { dateLong, inr, num, pct, signed } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const COLS: [string, string, string][] = [['Monitor', 'MONITOR', 'Monitor'], ['Low Priority', 'ATTENTION', 'Low Priority'], ['Medium Priority', 'ACTION REQUIRED', 'Medium Priority'], ['High Priority', 'HIGH PRIORITY', 'High Priority']]

export default function Decisions() {
  const { route } = useFilters(); const [q, setQ] = useSearchParams(); const nav = useNavigate(); const ev = useEvidence()
  const [tab, setTab] = useState<'feed' | 'board'>('feed'); const [dx, setDx] = useState(''); const [pr, setPr] = useState('')
  const s = useApi<RecList>('/recommendations'); const [local, setLocal] = useState<Record<string, 'accepted' | 'dismissed'>>({}); const [note, setNote] = useState<string | null>(null)
  const rid = q.get('rec')
  const decide = async (id: string, d: 'accepted' | 'dismissed') => { try { const r = await recordDecision(id, d); setLocal(x => ({ ...x, [id]: d })); setNote(r.notice) } catch { setNote('Could not record the decision.') } }
  return <Page eyebrow="AI decision center" title="What should management do?" badge={s.data} lede="Recommendations come from the rule-based decision engine, with an optional LLM explanation layer. Accept / Dismiss records an analytical decision only — no booking or operational system is touched.">
    <Async s={s} what="recommendations">{d => {
      const items = d.items.filter(i => (route === 'all' || slug(i.service) === route) && (!dx || i.diagnosis === dx) && (!pr || i.priority === pr)).map(i => local[i.id] ? { ...i, decision: { decision: local[i.id], at: '' } } : i)
      const sel = d.items.find(i => i.id === rid)
      const diags = [...new Set(d.items.map(i => i.diagnosis))]
      return <>
        {note && <p className="notice" role="status">{note}</p>}
        {sel && <Focus rid={sel.id} onClose={() => setQ({})} onDecide={decide} local={local} />}
        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', margin: '10px 0 16px' }}>
          <div className="seg" role="group" aria-label="View">{(['feed', 'board'] as const).map(t => <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>{t === 'feed' ? 'Recommendation feed' : 'Action board'}</button>)}</div>
          <select aria-label="Diagnosis filter" value={dx} onChange={e => setDx(e.target.value)}><option value="">All diagnoses</option>{diags.map(x => <option key={x}>{x}</option>)}</select>
          <select aria-label="Priority filter" value={pr} onChange={e => setPr(e.target.value)}><option value="">All priorities</option>{COLS.map(c => <option key={c[0]}>{c[0]}</option>)}</select>
          <Chip>{items.length} decisions</Chip></div>
        {tab === 'feed' ? <div className="grid g3">{items.slice(0, 60).map(r => <DecisionCard key={r.id} r={r} onEvidence={() => ev(r.id)} onWhatIf={() => nav(`/whatif?rec=${r.id}`)} onAccept={() => decide(r.id, 'accepted')} onDismiss={() => decide(r.id, 'dismissed')} onOpen={() => setQ({ rec: r.id })} />)}</div>
          : <><p className="notice">Placement follows the engine's actionability priority. Appearing on the board does not mean any action has been executed.</p>
            <div className="board">{[...COLS].reverse().map(([p, l]) => <div className="col" key={p}><h4>{l} · {items.filter(i => i.priority === p).length}</h4>{items.filter(i => i.priority === p).slice(0, 12).map(i => <button key={i.id} className="mini" onClick={() => setQ({ rec: i.id })}><b>{i.origin} → {i.destination}</b><div style={{ color: 'var(--muted)' }}>{i.date} · {i.action}</div><DiagChip d={i.diagnosis} /></button>)}</div>)}</div></>}
        {items.length > 60 && tab === 'feed' && <p className="notice">Showing the 60 highest-actionability decisions. Use filters to narrow.</p>}</> }}</Async></Page>
}

function Focus({ rid, onClose, onDecide, local }: { rid: string; onClose: () => void; onDecide: (id: string, d: 'accepted' | 'dismissed') => void; local: Record<string, string> }) {
  const s = useApi<RecDetail>(`/recommendations/${rid}`); const nav = useNavigate(); const ev = useEvidence()
  const [ex, setEx] = useState<Explain | null>(null); const [busy, setBusy] = useState(false); const [question, setQuestion] = useState(''); const [open, setOpen] = useState(false)
  const ask = async () => { setBusy(true); try { setEx(await explain(rid, question)) } catch { setEx(null) } finally { setBusy(false) } }
  const view = useMemo(() => ex, [ex])
  return <Async s={s} what="the recommendation">{d => { const r: Recommendation = d.recommendation; return <Card className="" title={<>DECISION REQUIRED · {r.origin} → {r.destination}</>} note={<button className="btn sm ghost" onClick={onClose}>Close</button>}>
    <div className="grid g2"><div>
      <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginBottom: 8 }}><DiagChip d={r.diagnosis} /><PriorityChip p={r.priority} /><Chip>{dateLong(r.date)}</Chip>{local[rid] && <Chip tone="good">{local[rid].toUpperCase()} · analytical record</Chip>}</div>
      <h2>Recommended action: {r.action}</h2>
      <p><b>Why this recommendation?</b> {r.root_cause}</p><p style={{ color: 'var(--muted)' }}>{r.narrative}</p>
      <div className="ev"><span>Forecast demand <b>{num(r.metrics.forecast_demand, 1)}</b></span><span>Benchmark <b>{num(r.benchmark.demand, 1)}</b></span><span>Demand gap <b>{signed(r.gaps.demand_pct)}</b></span><span>Occupancy <b>{pct(r.metrics.occupancy)}</b></span><span>Revenue gap <b>{signed(r.gaps.revenue_pct)}</b></span><span>Cancellation <b>{pct(r.metrics.cancellation_rate)}</b></span></div>
      <p style={{ marginTop: 10 }}>Actionability <b className="mono">{num(r.actionability, 0)} / 100</b> · Confidence <b>{r.confidence_band}</b> ({num(r.confidence_percent, 0)}%)</p>
      <div className="do"><b>DO</b><br />{r.do}</div><div className="dont" style={{ marginTop: 8 }}><b>DON'T</b><br />{r.dont}</div></div>
      <div><h3>Expected scenario impact <Chip tone="info">SCENARIO ESTIMATE</Chip></h3>
        <table><tbody><tr><td>Occupancy</td><td className="r num">{pct(r.metrics.occupancy)} → {pct(r.scenario.occupancy)}</td></tr><tr><td>Revenue</td><td className="r num">{inr(r.metrics.revenue)} → {inr(r.scenario.revenue)}</td></tr><tr><td>Cancellation</td><td className="r num">{pct(r.metrics.cancellation_rate)} → {pct(r.scenario.cancellation_rate)}</td></tr></tbody></table>
        <p className="notice">{r.scenario.label}</p>
        <h3 style={{ marginTop: 12 }}>What the AI does NOT know</h3><ul style={{ margin: '4px 0', paddingLeft: 18 }}>{d.what_ai_does_not_know.map(x => <li key={x}>{x}</li>)}</ul>
        <h3 style={{ marginTop: 12 }}>Limitations</h3><ul style={{ margin: '4px 0', paddingLeft: 18 }}>{d.limitations.map(x => <li key={x}>{x}</li>)}</ul>
        <h3 style={{ marginTop: 12 }}>Recommended next step</h3><p style={{ margin: '4px 0' }}>Review the evidence, run the what-if, then record a decision. Execution happens outside this system.</p></div></div>
    <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', margin: '12px 0' }}><button className="btn sm ghost" onClick={() => ev(rid)}>View evidence trail</button><button className="btn sm ghost" onClick={() => nav(`/whatif?rec=${rid}`)}>Run what-if</button><button className="btn sm" onClick={() => onDecide(rid, 'accepted')}>Accept (record)</button><button className="btn sm ghost" onClick={() => onDecide(rid, 'dismissed')}>Dismiss</button></div>
    <details open={open} onToggle={e => setOpen((e.target as HTMLDetailsElement).open)}><summary style={{ cursor: 'pointer', fontWeight: 600 }}>AI explanation (evidence-only)</summary>
      <p className="notice">The explainer receives only the aggregated evidence package above — never customer records. It cannot change numbers or rules.</p>
      <div style={{ display: 'flex', gap: 8 }}><input type="text" style={{ flex: 1 }} maxLength={300} placeholder="Optional question about this evidence…" value={question} onChange={e => setQuestion(e.target.value)} aria-label="Question about the evidence" /><button className="btn sm amber" onClick={ask} disabled={busy}>{busy ? 'Working…' : 'Explain'}</button></div>
      {view && <div style={{ marginTop: 10 }}><div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}><Chip tone={view.status.startsWith('Review') || view.status.startsWith('Fallback') ? 'warn' : 'good'}>{view.status}</Chip><Chip>provider: {view.provider}</Chip><Chip tone={view.consistency === 'Aligned' ? 'good' : 'warn'}>{view.consistency}</Chip></div>
        {view.note && <p className="notice">{view.note}</p>}{view.unsupported_numbers.length > 0 && <p className="notice">Numbers not found in the evidence: {view.unsupported_numbers.join(', ')} — treat as unverified.</p>}
        <p><b>Situation.</b> {view.explanation.business_situation}</p><p><b>Reason.</b> {view.explanation.primary_reason}</p><p><b>Why.</b> {view.explanation.why}</p><p><b>Avoid.</b> {view.explanation.avoid}</p><p><b>Confidence.</b> {view.explanation.confidence}</p><p><b>Scenario note.</b> {view.explanation.scenario_note}</p></div>}</details></Card> }}</Async>
}
