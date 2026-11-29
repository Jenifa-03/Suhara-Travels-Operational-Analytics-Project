import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Page } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { ForecastResp } from '../types/api'
import { dateShort, num, signed } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export default function Demand() {
  const { route } = useFilters(); const nav = useNavigate()
  const s = useApi<ForecastResp>('/forecast'); const [win, setWin] = useState(60)
  return <Page eyebrow="Demand intelligence" title="How much demand is coming, and is it normal for each route?" badge={s.data}
    lede="Historical seat demand and 30-day forecast, benchmarked against each route's own history. Labels such as 'above normal' follow the project's gap categories.">
    <Async s={s} what="demand intelligence">{d => { const series = d.series.filter(x => route === 'all' || slug(x.service) === route); return <>
      <div className="seg" role="group" aria-label="History window" style={{ marginBottom: 14 }}>{[[30, 'Last 30 days'], [60, 'Last 60'], [120, 'Last 120']].map(([n, l]) => <button key={n} aria-pressed={win === n} onClick={() => setWin(n as number)}>{l}</button>)}</div>
      <div className="grid g3">{series.map(x => <Card key={x.service}><div style={{ display: 'flex', justifyContent: 'space-between' }}><h3>{x.service}</h3><Chip tone={x.trend === 'Increasing' ? 'good' : x.trend === 'Declining' ? 'bad' : 'mute'}>{x.trend === 'Increasing' ? '↑' : x.trend === 'Declining' ? '↓' : '→'} {x.trend}</Chip></div>
        <div style={{ margin: '8px 0', fontSize: 13 }}>Benchmark <b className="mono">{num(x.benchmark_demand, 1)}</b> seats/day · avg forecast gap <b className="mono">{signed(x.forecast.reduce((a, b) => a + b.Demand_Gap_Percent, 0) / x.forecast.length)}</b></div>
        <Chip tone="info">{x.gap_category}</Chip> {x.model && <Chip>{x.model.name} · WMAPE {num(x.model.wmape_percent, 1)}%</Chip>}
        <div><button className="btn sm ghost" style={{ marginTop: 8 }} onClick={() => nav(`/routes/${slug(x.service)}`)}>Route profile →</button></div></Card>)}</div>
      <div className="grid" style={{ marginTop: 16 }}>{series.map(x => <Card key={x.service} title={`Historical vs forecast demand — ${x.service}`} note="dashed line = historical benchmark"><Trend x={x} win={win} /></Card>)}</div>
      <div className="grid g2" style={{ marginTop: 16 }}><Card title="Which route carries the most forecast demand?"><Chart label="Route comparison" option={{ tooltip: { trigger: 'item' }, xAxis: { type: 'category', data: series.map(x => x.service) }, yAxis: { type: 'value', name: 'seats (30d)' }, series: [{ type: 'bar', data: series.map(x => Math.round(x.forecast.reduce((a, b) => a + b.Forecasted_Demand_Seats, 0))), itemStyle: { color: '#0D1B2A' } }] }} /></Card>
        <Card title="Which weekdays are busiest?" note="historical average seats"><Heat d={d} series={series.map(x => x.service)} /></Card></div>
      <p className="notice">{d.uncertainty}</p></> }}</Async></Page>
}
function Trend({ x, win }: { x: ForecastResp['series'][number]; win: number }) {
  const opt = useMemo(() => { const h = x.history.slice(-win); const cats = [...h.map(a => a['Journey Date']), ...x.forecast.map(a => a.Forecast_Date)]
    return { dataZoom: [{ type: 'inside' }], xAxis: { type: 'category', data: cats.map(dateShort) }, yAxis: { type: 'value', name: 'seats/day' }, series: [
      { name: 'Historical', type: 'line', data: [...h.map(a => a.Seats_Booked), ...x.forecast.map(() => null)], symbol: 'none', lineStyle: { width: 2 } },
      { name: 'Forecast', type: 'line', data: [...h.map(() => null), ...x.forecast.map(a => a.Forecasted_Demand_Seats)], lineStyle: { width: 3, color: '#E3A008' }, itemStyle: { color: '#E3A008' }, areaStyle: { opacity: .12, color: '#E3A008' } },
      { name: 'Historical benchmark', type: 'line', data: cats.map(() => x.benchmark_demand), symbol: 'none', lineStyle: { type: 'dashed', color: '#5B6675' } }] } }, [x, win])
  return <Chart option={opt} label={`Historical and forecast demand for ${x.service}`} />
}
function Heat({ d, series }: { d: ForecastResp; series: string[] }) {
  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const data = d.weekday_pattern.filter(w => series.includes(w.service)).map(w => [days.indexOf(w.weekday), series.indexOf(w.service), +w.avg_seats.toFixed(1)])
  const max = Math.max(...data.map(x => x[2] as number), 1)
  return <Chart height={220} label="Weekday heatmap" option={{ tooltip: { position: 'top' }, grid: { left: 150, right: 20, top: 10, bottom: 50 }, legend: undefined, xAxis: { type: 'category', data: days.map(x => x.slice(0, 3)) }, yAxis: { type: 'category', data: series },
    visualMap: { min: 0, max, orient: 'horizontal', left: 'center', bottom: 0, inRange: { color: ['#F4F1EA', '#E3A008', '#0D1B2A'] } }, series: [{ type: 'heatmap', data, label: { show: true } }] }} />
}
