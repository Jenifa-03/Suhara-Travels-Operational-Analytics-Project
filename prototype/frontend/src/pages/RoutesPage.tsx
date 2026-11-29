import { useNavigate } from 'react-router-dom'
import { RouteNetwork } from '../components/RouteNetwork'
import { Async, Card, Chip, DiagChip, Page, RouteHealth } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { Overview } from '../types/api'
import { inrK, num, pct } from '../utils/format'

export default function RoutesPage() {
  const nav = useNavigate(); const { horizon } = useFilters(); const s = useApi<Overview>(`/overview?horizon=${horizon}`)
  return <Page eyebrow="Route intelligence" title="Every route as an operational intelligence unit" badge={s.data} lede="Each card shows the route's forecast, benchmark gaps, diagnosis and recommended action. Routes with insufficient date coverage are shown honestly as not forecast.">
    <Async s={s} what="route intelligence">{d => <>
      <Card title="Which routes carry the most intensity?"><RouteNetwork routes={d.routes} onSelect={id => nav(`/routes/${id}`)} /></Card>
      <div className="grid g3" style={{ marginTop: 16 }}>{d.routes.map(r => { const w = r.window; return <Card key={r.id}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}><h3>{r.origin} → {r.destination}</h3>{r.forecast_eligible ? <Chip tone="good">Forecast</Chip> : <Chip tone="warn">Coverage limited</Chip>}</div>
        {w ? <><div style={{ margin: '8px 0' }}><DiagChip d={w.dominant_diagnosis} /> → <b>{w.dominant_action}</b></div>
          <table><tbody><tr><td>Demand</td><td className="r num">{num(w.forecast_demand)} seats</td></tr><tr><td>Occupancy / capacity</td><td className="r num">{pct(w.avg_occupancy)} / {r.estimated_capacity}</td></tr>
            <tr><td>Revenue</td><td className="r num">{inrK(w.revenue)}</td></tr><tr><td>Cancellation</td><td className="r num">{pct(w.avg_cancellation)}</td></tr>
            <tr><td>Actionability · confidence</td><td className="r num">{num(w.avg_actionability, 0)} · {num(w.avg_confidence, 0)}%</td></tr></tbody></table>
          <RouteHealth r={{ gaps: w.gaps, gap_categories: w.gaps.categories }} /></> :
          <p style={{ color: 'var(--muted)' }}>Only {num(r.coverage_percent, 1)}% of expected service dates were observed (threshold 95%). Per the implemented methodology this route is not forecast, so no prediction or recommendation is generated.</p>}
        <button className="btn sm ghost" style={{ marginTop: 10 }} onClick={() => nav(`/routes/${r.id}`)}>Open profile →</button></Card> })}</div></>}</Async></Page>
}
