import { useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Chart } from '../charts/Chart'
import { useEvidence } from '../components/EvidenceDrawer'
import { RouteNetwork } from '../components/RouteNetwork'
import { Async, Card, DecisionCard, DiagChip, Kpi, RouteHealth, Page, Chip } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { Overview } from '../types/api'
import { dateShort, inrK, num, pct, signed, stateColor } from '../utils/format'

const Story = ({ n, t, d }: { n: string; t: string; d: string }) => <div className="story"><span className="n">{n}</span><div><h2>{t}</h2><p>{d}</p></div></div>

export default function CommandCenter() {
  const { horizon, route } = useFilters(); const nav = useNavigate(); const ev = useEvidence()
  const s = useApi<Overview>(`/overview?horizon=${horizon}`)
  return <Page eyebrow="Executive command center" title="Where should management focus right now?" badge={s.data}
    lede="From operational data to actionable travel decisions. Every number below is aggregated route-level analytics — no customer records.">
    <Async s={s} what="the command center">{d => <Body d={d} route={route} nav={nav} ev={ev} />}</Async></Page>
}

function Body({ d, route, nav, ev }: { d: Overview; route: string; nav: (p: string) => void; ev: (id: string) => void }) {
  const k = d.kpis; const arrow = { up: '↑', down: '↓', flat: '→' }
  const top = useMemo(() => d.top_decisions.filter(r => route === 'all' || r.service.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') === route), [d, route])
  const dates = d.daily.map(x => dateShort(x.Forecast_Date))
  const demandOpt = { xAxis: { type: 'category', data: dates }, yAxis: { type: 'value', name: 'seats/day' }, series: [
    { name: 'Forecast demand', type: 'line', smooth: true, data: d.daily.map(x => Math.round(x.demand)), areaStyle: { opacity: .12 }, lineStyle: { width: 3 } },
    { name: 'Historical benchmark', type: 'line', data: d.daily.map(x => Math.round(x.bench_demand)), lineStyle: { type: 'dashed' }, symbol: 'none' }] }
  const revOpt = { xAxis: { type: 'category', data: dates }, yAxis: { type: 'value', name: '₹/day' }, series: [
    { name: 'Forecast revenue', type: 'bar', data: d.daily.map(x => Math.round(x.revenue)), itemStyle: { color: '#0F7B78' } },
    { name: 'Benchmark revenue', type: 'line', data: d.daily.map(x => Math.round(x.bench_revenue)), lineStyle: { type: 'dashed' }, symbol: 'none' }] }
  const states = ['Under-utilization', 'Moderate Utilization', 'High Utilization', 'Capacity Pressure']
  const occOpt = { tooltip: { trigger: 'item' }, xAxis: { type: 'value', name: 'service-days' }, yAxis: { type: 'category', data: states }, grid: { left: 130, right: 20, top: 8, bottom: 30 }, legend: undefined,
    series: [{ type: 'bar', data: states.map(s => ({ value: d.business_state_counts[s] ?? 0, itemStyle: { color: stateColor[s] } })), label: { show: true, position: 'right' } }] }
  const cancelOpt = { xAxis: { type: 'category', data: dates }, yAxis: { type: 'value', name: '%', min: 0 }, series: [{ name: 'Predicted cancellation rate', type: 'line', smooth: true, data: d.daily.map(x => +x.cancellation.toFixed(2)), itemStyle: { color: '#B8341F' } }] }
  const dx = Object.entries(d.diagnosis_counts).sort((a, b) => b[1] - a[1])
  const attention = d.routes.filter(r => (r.window?.high_priority_days ?? 0) > 0).sort((a, b) => (b.window?.high_priority_days ?? 0) - (a.window?.high_priority_days ?? 0))
  return <>
    <div className="hero"><div><div className="eyebrow" style={{ color: '#E3A008' }}>Suhara Travels · Decision Pulse</div><h1>Data in. <em>Decisions</em> out.</h1>
      <p>Forecast window {d.period.start} → {d.period.end}. Predictions come from pre-computed models; diagnosis and scenarios follow the rules of the analytics notebooks.</p></div>
      <div><RouteNetwork routes={d.routes} onSelect={id => nav(`/routes/${id}`)} /></div></div>

    <Story n="01" t="What is happening?" d="Decision Pulse compares the forecast with each route's own historical benchmark." />
    <div className="pulse" role="list" aria-label="Decision pulse">{d.pulse.map(p => <div key={p.metric} role="listitem"><small>{p.metric}</small><div className="v"><span className="arr" aria-hidden>{arrow[p.direction]}</span> {signed(p.gap, 1, p.unit)}</div><div style={{ fontSize: 12.5, color: '#C9D5E3' }}>{p.category}</div></div>)}</div>
    <div className="grid g5" style={{ marginTop: 16 }}>
      <Kpi label="Forecast demand" value={num(k.forecast_demand)} sub="seats" /><Kpi label="Expected active seats" value={num(k.active_seats)} sub="after cancellations" />
      <Kpi label="Expected occupancy" value={pct(k.avg_occupancy)} sub="avg vs estimated capacity" /><Kpi label="Expected revenue" value={inrK(k.revenue)} sub="model forecast" />
      <Kpi label="Cancellation risk" value={pct(k.avg_cancellation)} sub="predicted rate" /></div>
    <div className="grid g4" style={{ marginTop: 16 }}>
      <Kpi label="Routes needing attention" value={k.routes_needing_attention} sub={`of ${k.services_forecasted} forecast routes`} onClick={() => nav('/routes')} />
      <Kpi label="Critical decisions" value={k.critical_decisions} sub="high-priority service-days" onClick={() => nav('/decisions')} />
      <Kpi label="Recommended actions" value={k.recommended_actions} sub="excluding 'maintain'" onClick={() => nav('/decisions')} />
      <Kpi label="Routes without a forecast" value={d.coverage_limited_services.length} sub="coverage below 95%" onClick={() => nav('/data-quality')} /></div>

    <Story n="02" t="What is likely to happen?" d="Point forecasts (no prediction interval is produced by the selected models)." />
    <div className="grid g2"><Card title="Demand outlook vs historical route benchmark"><Chart option={demandOpt} label="Forecast demand versus historical benchmark" /></Card>
      <Card title="Revenue outlook vs historical route benchmark"><Chart option={revOpt} label="Forecast revenue versus benchmark" /></Card>
      <Card title="Forecast occupancy and capacity pressure" note="business-state thresholds from the project"><Chart option={occOpt} height={220} label="Service days per business state" /></Card>
      <Card title="Where is cancellation risk heading?" note="predicted risk, not causes"><Chart option={cancelOpt} height={220} label="Predicted cancellation rate" /></Card></div>

    <Story n="03" t="Why is it happening?" d="Diagnosis is rule-based on the four gaps against benchmark." />
    <div className="grid g12"><Card title="What kinds of problems dominate?">{dx.map(([n, c]) => <div key={n} style={{ display: 'flex', justifyContent: 'space-between', padding: '6px 0', borderBottom: '1px solid var(--line)' }}><DiagChip d={n} /><b className="mono">{c}</b></div>)}
      <button className="btn sm ghost" style={{ marginTop: 10 }} onClick={() => nav('/diagnosis')}>Open diagnosis engine →</button></Card>
      <Card title="What needs attention?" note="click a route">{attention.length === 0 && <p>No high-priority days in this window.</p>}
        {attention.map(r => <button key={r.id} className="mini" onClick={() => nav(`/routes/${r.id}`)}><div style={{ display: 'flex', justifyContent: 'space-between' }}><b>{r.origin} → {r.destination}</b><Chip tone="bad">{r.window?.high_priority_days} high-priority days</Chip></div>
          <div style={{ margin: '4px 0' }}><DiagChip d={r.window?.dominant_diagnosis ?? ''} /> → <b>{r.window?.dominant_action}</b></div>{r.window && <RouteHealth r={{ gaps: r.window.gaps, gap_categories: r.window.gaps.categories }} />}</button>)}
        {d.coverage_limited_services.length > 0 && <p className="notice">Not forecast (coverage limitation): {d.coverage_limited_services.join(', ')}.</p>}</Card></div>

    <Story n="04" t="What should management do?" d="Highest-actionability recommendations in this window. Accepting records a decision only — nothing is executed." />
    <div className="grid g3">{top.slice(0, 3).map(r => <DecisionCard key={r.id} r={r} onEvidence={() => ev(r.id)} onWhatIf={() => nav(`/whatif?rec=${r.id}`)} onOpen={() => nav(`/decisions?rec=${r.id}`)} />)}
      {top.length === 0 && <p>No decisions for the selected route in the top list.</p>}</div>

    <Story n="05" t="What could happen if we act?" d="Scenario estimates use stated assumptions and are not guaranteed outcomes." />
    <Card><p style={{ margin: 0 }}>Open the <button className="btn sm amber" onClick={() => nav(`/whatif${top[0] ? `?rec=${top[0].id}` : ''}`)}>What-if simulator</button> to compare the base case with a scenario for any recommendation.</p></Card>

    <Story n="06" t="Decision timeline" d="How every recommendation is produced." />
    <Card><ol className="trail">{d.timeline.map(t => <li key={t.step}><b>{t.step}</b>{t.detail}</li>)}</ol></Card></>
}
