import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Kpi, Page } from '../components/ui'
import { useApi } from '../hooks/useApi'
import type { DQResp } from '../types/api'
import { num, pct } from '../utils/format'

export default function DataQuality() {
  const s = useApi<DQResp>('/data-quality')
  return <Page eyebrow="Data quality center" title="How much can we trust the data behind each decision?" badge={s.data} lede="Data limitations are shown, not hidden: they flow into model confidence and then into decision confidence.">
    <Async s={s} what="data quality">{d => { const a = d.audit as Record<string, Record<string, number | string | boolean>>; const b = a.bookings, c = a.cancellations, l = a.linkage
      return <>
        <div className="pipe" style={{ marginBottom: 16 }}>{d.chain.map((x, i) => <span key={x}>{i > 0 && '→ '}<Chip tone="info">{x}</Chip> </span>)}</div>
        <div className="grid g4"><Kpi label="Duplicate rows" value={`${b.duplicate_rows} / ${c.duplicate_rows}`} sub="bookings / cancellations" /><Kpi label="Business key" value={b.unique_business_key ? 'Unique ✓' : 'Not unique'} sub={`'${b.business_key}' validated on both files`} />
          <Kpi label="Booking ↔ cancellation link" value={`${l.linkage_rate_pct}%`} sub={`${l.cancellations_not_found} unmatched cancellations`} /><Kpi label="Rows audited" value={num(Number(b.rows) + Number(c.rows))} sub={`${num(Number(b.rows))} bookings · ${num(Number(c.rows))} cancellations`} /></div>
        {(() => { const sc = a.seat_count as Record<string, string | number> | undefined; return sc ? <Card title="Seat-count correction applied in this application" className=""><p>{String(sc.finding)}</p>
          <table><tbody><tr><td>As-submitted pipeline</td><td className="r num">{num(Number(sc.as_submitted_seat_tokens))} seats · {sc.as_submitted_avg_per_booking} per booking</td></tr>
            <tr><td>Corrected (descriptor removed)</td><td className="r num">{num(Number(sc.corrected_seats))} seats · {sc.corrected_avg_per_booking} per booking</td></tr></tbody></table>
          <p className="notice">{String(sc.check)}. {String(sc.treatment)}</p></Card> : null })()}
        <div className="grid g2" style={{ marginTop: 16 }}>
          <Card title="Which services have enough date coverage to forecast?" note={`threshold ${d.coverage_threshold_percent}%`}><Chart label="Service coverage" option={{ tooltip: { trigger: 'item' }, legend: undefined, grid: { left: 150, right: 30, top: 10, bottom: 24 }, xAxis: { type: 'value', max: 100, name: '%' }, yAxis: { type: 'category', data: d.coverage.map(x => x.Service) },
            series: [{ type: 'bar', data: d.coverage.map(x => ({ value: +x.Coverage_Percent.toFixed(1), itemStyle: { color: x.Forecast_Eligible ? '#2B7A4B' : '#B8341F' } })), label: { show: true, position: 'right', formatter: '{c}%' }, markLine: { symbol: 'none', data: [{ xAxis: d.coverage_threshold_percent }], lineStyle: { color: '#0D1B2A', type: 'dashed' } } }] }} /></Card>
          <Card title="Forecasting coverage limitation">{d.limitations.length ? <><p>The following services were <b>not forecast</b>, per the implemented methodology (only services with ≥95% observed date coverage are forecast):</p><ul>{d.limitations.map(x => <li key={x}>{x}</li>)}</ul><p className="notice">No predictions, diagnoses or recommendations are generated for these routes; they appear with historical context only.</p></> : <p>All services meet the coverage threshold.</p>}</Card></div>
        <Card title="Findings from the audit and cleaning notebooks"><div className="tblwrap"><table><thead><tr><th>Check</th><th className="r">Bookings</th><th className="r">Cancellations</th><th>Handling</th></tr></thead><tbody>
          <tr><td>Journey dates stored as Excel serial numbers</td><td className="r num">{num(Number(b.raw_journey_dates_as_excel_serial))}</td><td className="r num">{num(Number(c.raw_journey_dates_as_excel_serial))}</td><td>Mixed-format parser converts serials and dd/mm/yyyy text</td></tr>
          <tr><td>Rows outside Sep-2025 → Aug-2026 after cleaning</td><td className="r num">{num(Number(b.outside_project_period_after_cleaning))}</td><td className="r num">{num(Number(c.outside_project_period_after_cleaning))}</td><td>Kept in source; analysis restricted to the project period</td></tr>
          <tr><td>Transaction ID missing</td><td className="r num">{pct(Number(b.missing_transaction_id_pct), 0)}</td><td className="r num">{pct(Number(c.missing_transaction_id_pct), 0)}</td><td>Field is neither used nor exposed</td></tr>
          <tr><td>Coach number missing</td><td className="r num">{b.missing_coach_no}</td><td className="r num">{c.missing_coach_no}</td><td>Capacity estimated from observed seat counts</td></tr>
          <tr><td>Unmatched cancellation records</td><td className="r">—</td><td className="r num">{l.cancellations_not_found}</td><td>Visible limitation on cancellation analytics</td></tr></tbody></table></div>
          <p className="notice">Audit source: {String(a.source ?? '')}. Only aggregate counts are displayed; no customer-level data is loaded into the application.</p></Card></> }}</Async></Page>
}
