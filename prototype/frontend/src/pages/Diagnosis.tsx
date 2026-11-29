import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Chart } from '../charts/Chart'
import { useEvidence } from '../components/EvidenceDrawer'
import { Async, Card, DiagChip, Page } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { DiagResp, Recommendation } from '../types/api'
import { pct, signed } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export default function Diagnosis() {
  const { route } = useFilters(); const s = useApi<DiagResp>('/diagnosis'); const [sel, setSel] = useState<Recommendation | null>(null); const nav = useNavigate(); const ev = useEvidence()
  return <Page eyebrow="Business diagnosis engine" title="What kind of problem is each route-day facing?" badge={s.data} lede="Signals → diagnosis → root cause → implication. Rules are applied in order, exactly as implemented in the analytics notebook.">
    <Async s={s} what="business diagnosis">{d => { const items = d.items.filter(i => route === 'all' || slug(i.service) === route); const cur = sel && items.find(i => i.id === sel.id) ? sel : items[0]
      return <><div className="grid g12">
        <Card title="Diagnosis rules (evaluated top to bottom)"><table><tbody>{d.rules.map((r, i) => <tr key={r.diagnosis}><td className="mono">{i + 1}</td><td><DiagChip d={r.diagnosis} /></td><td style={{ fontSize: 12.5 }}>{r.rule}</td></tr>)}</tbody></table></Card>
        <Card title="Live diagnosis flow" note="pick a route-day below">{cur && <div className="flow">
          <div className="stepbox"><b>CURRENT SIGNALS</b> — {cur.origin} → {cur.destination}, {cur.date}<div className="ev" style={{ marginTop: 6 }}><span>Demand gap <b>{signed(cur.gaps.demand_pct)}</b></span><span>Occupancy gap <b>{signed(cur.gaps.occupancy_pts, 1, 'pp')}</b></span><span>Revenue gap <b>{signed(cur.gaps.revenue_pct)}</b></span><span>Cancellation gap <b>{signed(cur.gaps.cancellation_pts, 1, 'pp')}</b></span><span>Expected occupancy <b>{pct(cur.metrics.occupancy)}</b></span></div></div>
          <div className="arrow">↓</div><div className="stepbox"><b>DIAGNOSIS</b><div><DiagChip d={cur.diagnosis} /> <span style={{ marginLeft: 6 }}>Business state: {cur.business_state}</span></div></div>
          <div className="arrow">↓</div><div className="stepbox"><b>ROOT CAUSE (rule-based reading)</b><div>{cur.root_cause}</div></div>
          <div className="arrow">↓</div><div className="stepbox"><b>BUSINESS IMPLICATION</b><div>{cur.narrative}</div><p className="notice">Descriptive reading of the gaps — not a proven causal explanation.</p></div>
          <div style={{ display: 'flex', gap: 8, marginTop: 10 }}><button className="btn sm ghost" onClick={() => ev(cur.id)}>View evidence</button><button className="btn sm" onClick={() => nav(`/whatif?rec=${cur.id}`)}>Run what-if</button></div></div>}</Card></div>
      <div className="grid g2" style={{ marginTop: 16 }}><Card title="How are diagnoses distributed?"><Chart label="Diagnosis distribution" option={{ tooltip: { trigger: 'item' }, legend: undefined, xAxis: { type: 'value' }, yAxis: { type: 'category', data: Object.keys(d.counts) }, grid: { left: 130, right: 20, top: 8, bottom: 20 }, series: [{ type: 'bar', data: Object.values(d.counts), itemStyle: { color: '#0D1B2A' }, label: { show: true, position: 'right' } }] }} height={260} /></Card>
        <Card title="Pick a route-day to inspect" note={`${items.length} items`}><div style={{ maxHeight: 260, overflow: 'auto' }}>{items.map(i => <button key={i.id} className="mini" aria-pressed={cur?.id === i.id} onClick={() => setSel(i)} style={cur?.id === i.id ? { borderColor: 'var(--ink)', background: 'var(--paper)' } : undefined}><b>{i.date}</b> · {i.origin} → {i.destination} · <DiagChip d={i.diagnosis} /></button>)}</div></Card></div></> }}</Async></Page>
}
