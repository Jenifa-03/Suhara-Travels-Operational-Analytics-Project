import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Meter, Page } from '../components/ui'
import { useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { OccResp } from '../types/api'
import { dateShort, num, pct, stateColor } from '../utils/format'

const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
export default function Capacity() {
  const { route } = useFilters(); const s = useApi<OccResp>('/occupancy')
  return <Page eyebrow="Capacity & occupancy control" title="Where is capacity under pressure, and where are seats going empty?" badge={s.data} lede="Thresholds are the project's business-state rules; capacity is estimated from observed seat counts.">
    <Async s={s} what="capacity intelligence">{d => { const rs = d.routes.filter(r => route === 'all' || slug(r.service) === route); return <>
      <Card title="Business-state thresholds"><div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>{d.thresholds.map(t => <span key={t.state} className="chip" style={{ borderColor: stateColor[t.state], background: '#fff' }}><i style={{ width: 10, height: 10, background: stateColor[t.state], display: 'inline-block', borderRadius: 2 }} />{t.state} <b className="mono">{t.rule}</b></span>)}</div></Card>
      <div className="grid g3" style={{ marginTop: 16 }}>{rs.map(r => <Card key={r.service} title={r.service}>
        <Chart height={190} label={`Occupancy gauge ${r.service}`} option={{ tooltip: {}, legend: undefined, series: [{ type: 'gauge', min: 0, max: 100, startAngle: 200, endAngle: -20, radius: '95%', axisLine: { lineStyle: { width: 14, color: [[.5, stateColor['Under-utilization']], [.75, stateColor['Moderate Utilization']], [.9, stateColor['High Utilization']], [1, stateColor['Capacity Pressure']]] } }, pointer: { width: 4 }, detail: { formatter: '{value}%', fontSize: 22, offsetCenter: [0, '60%'] }, data: [{ value: +r.avg_occupancy.toFixed(1) }] }] }} />
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}><Chip tone={r.state === 'Capacity Pressure' ? 'bad' : r.state === 'High Utilization' ? 'warn' : 'good'}>{r.state}</Chip><Chip>{r.days_over_capacity} days demand &gt; capacity</Chip></div>
        <table style={{ marginTop: 8 }}><tbody><tr><td>Estimated capacity</td><td className="r num">{r.estimated_capacity} seats</td></tr><tr><td>Avg forecast demand</td><td className="r num">{num(r.avg_forecast_demand, 1)}</td></tr><tr><td>Avg active seats</td><td className="r num">{num(r.avg_active_seats, 1)}</td></tr><tr><td>Historical occupancy</td><td className="r num">{pct(r.historical_avg_occupancy)}</td></tr></tbody></table>
        <Meter v={r.avg_occupancy} label="Average occupancy" /></Card>)}</div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title="Seat utilization: demand vs active seats vs capacity"><Chart label="Seat utilization" option={{ tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: rs.map(r => r.service) }, yAxis: { type: 'value', name: 'seats' }, series: [{ name: 'Forecast demand', type: 'bar', data: rs.map(r => +r.avg_forecast_demand.toFixed(1)) }, { name: 'Active seats', type: 'bar', data: rs.map(r => +r.avg_active_seats.toFixed(1)), itemStyle: { color: '#E3A008' } }, { name: 'Est. capacity', type: 'bar', data: rs.map(r => r.estimated_capacity), itemStyle: { color: '#B8341F' } }] }} /></Card>
        <Card title="Future occupancy trend" note="reference lines at 50/75/90%"><Chart label="Occupancy trend" option={{ xAxis: { type: 'category', data: rs[0]?.daily.map(x => dateShort(x.Forecast_Date)) }, yAxis: { type: 'value', name: '%' }, series: rs.map((r, i) => ({ name: r.service, type: 'line', smooth: true, data: r.daily.map(x => x.Expected_Occupancy_Percentage), ...(i === 0 ? { markLine: { silent: true, symbol: 'none', data: [{ yAxis: 50 }, { yAxis: 75 }, { yAxis: 90 }], lineStyle: { type: 'dotted', color: '#5B6675' } } } : {}) })) }} /></Card></div>
      <Card title="How many days fall in each state?"><div className="tblwrap"><table><thead><tr><th>Route</th>{d.thresholds.map(t => <th key={t.state} className="r">{t.state}</th>)}</tr></thead><tbody>{rs.map(r => <tr key={r.service}><td>{r.service}</td>{d.thresholds.map(t => <td key={t.state} className="r num">{r.state_counts[t.state] ?? 0}</td>)}</tr>)}</tbody></table></div></Card>
      <p className="notice">{d.capacity_note} Days where demand exceeds capacity indicate unserved demand potential, not confirmed lost sales.</p></> }}</Async></Page>
}
