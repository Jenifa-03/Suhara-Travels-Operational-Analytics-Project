import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Chart } from '../charts/Chart'
import { Async, Card, Chip, DiagChip, Page, Scenario } from '../components/ui'
import { useApi } from '../hooks/useApi'
import { recordDecision, runScenario } from '../services/api'
import type { RecList, ScenarioResult, ScenariosResp } from '../types/api'
import { inrK, num, pct, signed } from '../utils/format'

export default function WhatIf() {
  const [q, setQ] = useSearchParams(); const nav = useNavigate()
  const list = useApi<RecList>('/recommendations'); const sc = useApi<ScenariosResp>('/scenarios')
  const items = list.data?.items ?? []; const rid = q.get('rec') ?? items[0]?.id ?? ''
  const rec = items.find(i => i.id === rid)
  const [action, setAction] = useState<string | null>(null); const [custom, setCustom] = useState(false); const [dl, setDl] = useState(0); const [cr, setCr] = useState(0)
  const [res, setRes] = useState<ScenarioResult | null>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState<string | null>(null)
  const act = action ?? rec?.action ?? 'Maintain Current Strategy'
  useEffect(() => { setAction(null); setCustom(false) }, [rid])
  useEffect(() => { if (!rid) return; let live = true; setBusy(true); setErr(null)
    runScenario(rid, act, custom ? { demand_lift: dl, cancellation_reduction: cr } : undefined).then(r => live && setRes(r)).catch(e => live && setErr(e.message ?? 'Scenario calculation unavailable.')).finally(() => live && setBusy(false))
    return () => { live = false } }, [rid, act, custom, dl, cr])
  const reset = () => { setAction(null); setCustom(false); setDl(0); setCr(0) }
  const preset = sc.data?.assumptions.find(a => a.action === act)
  const opt = useMemo(() => res && ({ tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: ['Demand (seats)', 'Active seats', 'Occupancy (%)', 'Cancellation (%)'] }, yAxis: { type: 'value' }, series: [
    { name: 'Base case', type: 'bar', data: [res.base.demand, res.base.active_seats, res.base.occupancy, res.base.cancellation_rate].map(v => +v.toFixed(1)), itemStyle: { color: '#0D1B2A' }, label: { show: true, position: 'top' } },
    { name: 'Scenario estimate', type: 'bar', data: [res.scenario.demand, res.scenario.active_seats, res.scenario.occupancy ?? 0, res.scenario.cancellation_rate].map(v => +v.toFixed(1)), itemStyle: { color: '#E3A008' }, label: { show: true, position: 'top' } }] }), [res])
  return <Page eyebrow="What-if simulator" title="What could happen if we take this action?" badge={list.data} lede="Compare the base forecast with a scenario. Scenario assumptions come from the analytics notebook; they are not learned causal effects and do not guarantee outcomes.">
    <Async s={list} what="recommendations">{() => <>
      <div className="grid g3"><Card title="1 · Choose a route-day"><label className="sr" htmlFor="rd">Recommendation</label><select id="rd" style={{ width: '100%' }} value={rid} onChange={e => setQ({ rec: e.target.value })}>{items.map(i => <option key={i.id} value={i.id}>{i.date} · {i.service} · {i.diagnosis}</option>)}</select>
        {rec && <p style={{ marginTop: 10 }}><DiagChip d={rec.diagnosis} /> Recommended: <b>{rec.action}</b></p>}</Card>
        <Card title="2 · Choose a scenario"><div style={{ display: 'grid', gap: 6 }}>{sc.data?.assumptions.map(a => <label key={a.action} style={{ display: 'flex', gap: 8 }}><input type="radio" name="sc" checked={act === a.action} onChange={() => { setAction(a.action); setCustom(false) }} /><span>{a.action} <span style={{ color: 'var(--muted)', fontSize: 12 }}>(demand +{a.demand_lift * 100}%, cancellations −{a.cancellation_reduction * 100}%)</span></span></label>)}</div></Card>
        <Card title="3 · Optional: custom assumptions" note="labelled custom"><label style={{ display: 'flex', gap: 8 }}><input type="checkbox" checked={custom} onChange={e => { setCustom(e.target.checked); if (e.target.checked) { setDl(preset?.demand_lift ?? 0); setCr(preset?.cancellation_reduction ?? 0) } }} /> Override assumptions</label>
          <div style={{ opacity: custom ? 1 : .4 }}><label>Demand lift: <b className="mono">{(dl * 100).toFixed(0)}%</b><input type="range" min={0} max={0.3} step={0.01} value={dl} disabled={!custom} onChange={e => setDl(+e.target.value)} /></label>
            <label>Cancellation reduction: <b className="mono">{(cr * 100).toFixed(0)}%</b><input type="range" min={0} max={0.5} step={0.01} value={cr} disabled={!custom} onChange={e => setCr(+e.target.value)} /></label></div>
          <button className="btn ghost sm" onClick={reset}>Reset scenario</button></Card></div>
      {err && <div className="state err" role="alert" style={{ marginTop: 16 }}><h3>Scenario calculation unavailable.</h3><p>{err}</p></div>}
      {res && <div style={{ marginTop: 16, opacity: busy ? .6 : 1 }}>
        <div className="grid g2"><Card title="BASE CASE"><Summary v={res.base} label="Base forecast" /></Card>
          <Card title={<>SCENARIO <Scenario /></>} note={res.assumptions.custom ? 'custom assumptions' : 'notebook assumptions'}><Summary v={res.scenario} label="Scenario estimate" /></Card></div>
        <div className="grid g21" style={{ marginTop: 16 }}><Card title="Base case vs scenario estimate">{opt && <Chart option={opt} label="Base versus scenario comparison" />}</Card>
          <Card title="Potential change"><div className="num" style={{ fontSize: 26 }}>{signed(res.change.occupancy_pts, 1, 'pp')}</div><div>occupancy</div><div className="num" style={{ fontSize: 26, marginTop: 8 }}>{signed(res.change.revenue_pct)}</div><div>revenue ({inrK(res.change.revenue)})</div>
            <p className="notice">{res.label} Revenue is a proxy scaled by active-seat change.</p>
            {res.exceeds_capacity && <Chip tone="warn">Scenario demand exceeds estimated capacity — occupancy above 100% means unserved demand, not achievable sales.</Chip>}
            <div style={{ marginTop: 10, display: 'flex', gap: 8, flexWrap: 'wrap' }}><button className="btn sm amber" disabled={!rec} onClick={async () => { try { const r = await recordDecision(rid, 'accepted'); setMsg(`Applied to recommendation as an analytical record. ${r.notice}`) } catch { setMsg('Could not record the decision.') } }}>Apply scenario to recommendation</button>
              <button className="btn sm ghost" onClick={() => nav(`/decisions?rec=${rid}`)}>Open decision</button></div>{msg && <p className="notice" role="status">{msg}</p>}</Card></div></div>}</>}</Async></Page>
}
function Summary({ v, label }: { v: Omit<ScenarioResult['base'], 'occupancy'> & { occupancy: number | null }; label: string }) {
  return <><div style={{ marginBottom: 6 }}><Chip tone="info">{v.business_state}</Chip> <DiagChip d={v.diagnosis} /></div><table><tbody><tr><td>Demand</td><td className="r num">{num(v.demand, 1)} seats</td></tr><tr><td>Active seats</td><td className="r num">{num(v.active_seats, 1)}</td></tr>
    <tr><td>Occupancy</td><td className="r num">{v.occupancy == null ? '—' : pct(v.occupancy)}</td></tr><tr><td>Cancellation</td><td className="r num">{pct(v.cancellation_rate)}</td></tr><tr><td>Revenue</td><td className="r num">{inrK(v.revenue)}</td></tr></tbody></table><span className="sr">{label}</span></>
}
