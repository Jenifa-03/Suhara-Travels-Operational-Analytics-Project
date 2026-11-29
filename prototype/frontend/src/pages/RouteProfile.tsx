import { useNavigate, useParams } from 'react-router-dom'
import { Chart } from '../charts/Chart'
import { useEvidence } from '../components/EvidenceDrawer'
import { Async, Card, Chip, DecisionCard, Kpi, Page, RouteHealth } from '../components/ui'
import { useApi } from '../hooks/useApi'
import type { RouteDetail } from '../types/api'
import { dateShort, inrK, num, pct } from '../utils/format'

export default function RouteProfile() {
  const { id } = useParams(); const nav = useNavigate(); const ev = useEvidence(); const s = useApi<RouteDetail>(`/routes/${id}`)
  return <Page eyebrow="Route profile" title={s.data ? `${s.data.origin} → ${s.data.destination}` : 'Route'} badge={s.data}>
    <Async s={s} what="route intelligence">{d => { const f = d.forecast, b = d.benchmark; const recs = d.recommendations; return <>
      {d.limitation && <div className="state" style={{ marginBottom: 16 }}><h3>Forecasting coverage limitation</h3><p>{d.limitation}</p><Chip tone="warn">DATA QUALITY → MODEL CONFIDENCE → DECISION CONFIDENCE</Chip></div>}
      <div className="grid g4"><Kpi label="Estimated capacity" value={d.estimated_capacity ?? '—'} sub={`observed max ${d.observed_max_seats} seats`} />
        <Kpi label="Date coverage" value={pct(d.coverage_percent)} sub={`${d.observed_dates}/${d.expected_dates} dates`} />
        <Kpi label="Historical avg demand" value={num(b?.Historical_Avg_Demand, 1)} sub="seats/day" /><Kpi label="Historical occupancy" value={pct(b?.Historical_Avg_Occupancy)} sub="benchmark" /></div>
      {f && <><div className="grid g4" style={{ marginTop: 16 }}><Kpi label="Forecast demand" value={num(f.forecast_demand)} sub="30-day seats" /><Kpi label="Forecast occupancy" value={pct(f.avg_occupancy)} sub={f.dominant_diagnosis} />
        <Kpi label="Forecast revenue" value={inrK(f.revenue)} sub="model output" /><Kpi label="Predicted cancellation" value={pct(f.avg_cancellation)} sub={`selected model: ${d.selected_model?.model ?? 'n/a'}`} /></div>
        <Card title="Route health across the four benchmark gaps" className="" ><RouteHealth r={{ gaps: f.gaps, gap_categories: f.gaps.categories }} /></Card>
        <div className="grid g2" style={{ marginTop: 16 }}>
          <Card title="Forecast demand vs benchmark by day"><Chart label="Route demand" option={{ xAxis: { type: 'category', data: recs.map(r => dateShort(r.date)) }, yAxis: { type: 'value' }, series: [{ name: 'Forecast', type: 'line', smooth: true, data: recs.map(r => r.metrics.forecast_demand), lineStyle: { width: 3 } }, { name: 'Benchmark', type: 'line', symbol: 'none', lineStyle: { type: 'dashed' }, data: recs.map(r => r.benchmark.demand) }, { name: 'Capacity', type: 'line', symbol: 'none', lineStyle: { color: '#B8341F' }, data: recs.map(r => r.metrics.estimated_capacity) }] }} /></Card>
          <Card title="Forecast occupancy vs benchmark"><Chart label="Route occupancy" option={{ xAxis: { type: 'category', data: recs.map(r => dateShort(r.date)) }, yAxis: { type: 'value', name: '%' }, series: [{ name: 'Expected occupancy', type: 'bar', data: recs.map(r => r.metrics.occupancy), itemStyle: { color: '#0F7B78' } }, { name: 'Benchmark', type: 'line', symbol: 'none', data: recs.map(r => r.benchmark.occupancy), lineStyle: { type: 'dashed' } }] }} /></Card></div>
        <h2 style={{ margin: '24px 0 10px' }}>Decisions for this route</h2>
        <div className="grid g3">{[...recs].sort((a, b) => (b.actionability ?? 0) - (a.actionability ?? 0)).slice(0, 6).map(r => <DecisionCard key={r.id} r={r} onEvidence={() => ev(r.id)} onWhatIf={() => nav(`/whatif?rec=${r.id}`)} onOpen={() => nav(`/decisions?rec=${r.id}`)} />)}</div></>}
      {!f && <Card title="Historical context only"><Chart label="History" option={{ xAxis: { type: 'category', data: d.history.map(h => dateShort(String(h['Journey Date']))) }, yAxis: { type: 'value' }, series: [{ name: 'Seats booked', type: 'line', data: d.history.map(h => h.Seats_Booked as number) }] }} /></Card>}</> }}</Async></Page>
}
