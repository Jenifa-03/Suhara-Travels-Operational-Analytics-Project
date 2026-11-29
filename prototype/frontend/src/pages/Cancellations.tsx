import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Page } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { CancelResp } from '../types/api'
import { dateShort, num, pct, signed } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export default function Cancellations() {
  const { route } = useFilters(); const s = useApi<CancelResp>('/cancellations')
  return <Page eyebrow="Cancellation intelligence" title="Where is predicted cancellation risk above the historical norm?" badge={s.data} lede="Predicted cancellation risk from an aggregate model. It describes association with route/date patterns — it does not explain why customers cancel.">
    <Async s={s} what="cancellation intelligence">{d => { const rs = d.routes.filter(r => route === 'all' || slug(r.service) === route); const months = [...new Set(d.monthly_history.map(m => m.month))].sort(); const svcs = [...new Set(d.monthly_history.map(m => m.service))]
      return <>
        <div className="grid g3">{rs.map(r => <Card key={r.service} title={r.service}><div className="num" style={{ fontSize: 26 }}>{pct(r.predicted_rate)}</div><div style={{ color: 'var(--muted)', fontSize: 12.5 }}>predicted vs {pct(r.historical_rate)} historical</div>
          <div style={{ margin: '8px 0' }}><Chip tone={r.gap_pts >= 2 ? 'bad' : r.gap_pts <= -2 ? 'good' : 'mute'}>{signed(r.gap_pts, 1, 'pp')} · {r.gap_category}</Chip></div><div style={{ fontSize: 12.5 }}>Predicted cancelled seats (30 days): <b className="mono">{num(r.predicted_cancelled_seats)}</b> — cancellation leakage</div></Card>)}</div>
        <div className="grid g2" style={{ marginTop: 16 }}>
          <Card title="Has the cancellation rate been trending up?" note="historical monthly, seats-based"><Chart label="Monthly cancellation history" option={{ xAxis: { type: 'category', data: months }, yAxis: { type: 'value', name: '%' }, series: svcs.filter(sv => route === 'all' || slug(sv) === route).map(sv => ({ name: sv, type: 'line', data: months.map(m => d.monthly_history.find(x => x.service === sv && x.month === m)?.rate ?? null) })) }} /></Card>
          <Card title="Predicted vs historical cancellation rate"><Chart label="Predicted vs historical" option={{ tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: rs.map(r => r.service) }, yAxis: { type: 'value', name: '%' }, series: [{ name: 'Historical', type: 'bar', data: rs.map(r => +r.historical_rate.toFixed(2)) }, { name: 'Predicted', type: 'bar', data: rs.map(r => +r.predicted_rate.toFixed(2)), itemStyle: { color: '#B8341F' } }] }} /></Card>
          <Card title="Daily cancellation gap vs benchmark (pp)"><Chart label="Cancellation gap" option={{ xAxis: { type: 'category', data: rs[0]?.daily.map(x => dateShort(x.Forecast_Date)) }, yAxis: { type: 'value', name: 'pp' }, series: rs.map(r => ({ name: r.service, type: 'line', data: r.daily.map(x => x.Cancellation_Gap_Points), markLine: { silent: true, symbol: 'none', data: [{ yAxis: 3 }], lineStyle: { color: '#B8341F', type: 'dashed' } } })) }} /></Card>
          <Card title="How is cancellation risk distributed across service-days?"><Chart label="Risk distribution" option={{ tooltip: { trigger: 'item' }, legend: undefined, xAxis: { type: 'category', data: Object.keys(d.gap_distribution) }, yAxis: { type: 'value' }, series: [{ type: 'bar', data: Object.values(d.gap_distribution), itemStyle: { color: '#2C5B8F' } }] }} /></Card></div>
        <p className="notice">{d.caveat} A +3 pp cancellation gap is the project's threshold for the 'Cancellation Leakage' diagnosis.</p></> }}</Async></Page>
}
