import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Kpi, Page } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { RevResp } from '../types/api'
import { dateShort, inr, inrK, num, pct, signed } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export default function Revenue() {
  const { route } = useFilters(); const s = useApi<RevResp>('/revenue')
  return <Page eyebrow="Revenue intelligence" title="Is forecast revenue above or below what each route normally earns?" badge={s.data} lede="Revenue figures are model outputs and historical aggregates only. Opportunity is expressed as gap against the route's own benchmark.">
    <Async s={s} what="revenue intelligence">{d => { const rs = d.routes.filter(r => route === 'all' || slug(r.service) === route); const months = [...new Set(d.monthly_history.map(m => m.month))].sort(); const total = rs.reduce((a, b) => a + b.forecast_revenue, 0)
      return <>
        <div className="grid g4"><Kpi label="Forecast revenue (30d)" value={inrK(total)} sub="selected routes" />{rs.slice(0, 3).map(r => <Kpi key={r.service} label={r.service} value={inrK(r.forecast_revenue)} sub={<>{signed(r.gap_pct)} vs benchmark · {inr(r.revenue_per_active_seat)}/active seat</>} />)}</div>
        <div className="grid g2" style={{ marginTop: 16 }}>
          <Card title="Revenue trend: historical monthly totals"><Chart label="Revenue trend" option={{ xAxis: { type: 'category', data: months }, yAxis: { type: 'value', name: '₹' }, series: d.monthly_history.reduce((acc: string[], x) => acc.includes(x.service) ? acc : [...acc, x.service], []).filter(sv => route === 'all' || slug(sv) === route).map(sv => ({ name: sv, type: 'line', data: months.map(m => d.monthly_history.find(x => x.service === sv && x.month === m)?.revenue ?? null) })) }} /></Card>
          <Card title="Which routes contribute the forecast revenue?"><Chart label="Route contribution" option={{ tooltip: { trigger: 'item' }, legend: { bottom: 0 }, series: [{ type: 'pie', radius: ['45%', '70%'], data: rs.map(r => ({ name: r.service, value: Math.round(r.forecast_revenue) })), label: { formatter: '{b}\n{d}%' } }] }} /></Card>
          <Card title="Revenue gap vs historical benchmark (%)"><Chart label="Revenue gap" option={{ tooltip: { trigger: 'item' }, legend: undefined, xAxis: { type: 'category', data: rs.map(r => r.service) }, yAxis: { type: 'value', name: '%' }, series: [{ type: 'bar', data: rs.map(r => ({ value: +r.gap_pct.toFixed(1), itemStyle: { color: r.gap_pct < 0 ? '#B8341F' : '#2B7A4B' } })), label: { show: true, position: 'top' } }] }} /></Card>
          <Card title="Daily forecast vs benchmark revenue"><Chart label="Daily revenue" option={{ xAxis: { type: 'category', data: rs[0]?.daily.map(x => dateShort(x.Forecast_Date)) }, yAxis: { type: 'value', name: '₹' }, series: rs.flatMap(r => [{ name: r.service, type: 'line', smooth: true, data: r.daily.map(x => Math.round(x.Predicted_Revenue)) }, { name: `${r.service} benchmark`, type: 'line', symbol: 'none', lineStyle: { type: 'dashed', opacity: .5 }, data: r.daily.map(x => Math.round(x.Historical_Avg_Revenue)) }]) }} /></Card></div>
        <Card title="Whole-period revenue summary (historical, all six services)"><div className="tblwrap"><table><thead><tr><th>Service</th><th className="r">Bookings</th><th className="r">Final net revenue</th><th className="r">Revenue / booking</th><th className="r">Cancellation rate</th></tr></thead><tbody>{d.service_summary.map(r => <tr key={String(r.Service)}><td>{r.Service}</td><td className="r num">{num(r.Bookings as number)}</td><td className="r num">{inr(r.Final_Net_Revenue as number)}</td><td className="r num">{inr(r.Revenue_per_Booking as number)}</td><td className="r num">{pct(r.Cancellation_Rate_Revenue as number)}</td></tr>)}</tbody></table></div></Card>
        <p className="notice">{d.note} <Chip>No waterfall shown: the project does not decompose revenue into additive drivers.</Chip></p></> }}</Async></Page>
}
