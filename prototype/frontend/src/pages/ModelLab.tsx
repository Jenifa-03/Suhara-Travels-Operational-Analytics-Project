import { useState } from 'react'
import { Chart } from '../charts/Chart'
import { Async, Card, Chip, Page } from '../components/ui'
import { useApi } from '../hooks/useApi'
import type { ModelResp } from '../types/api'
import { num } from '../utils/format'

const EXPLAIN: Record<string, string> = {
  'Seasonal Naive': 'Repeats the value observed one season (weekly cycle) earlier. A simple baseline every other model must beat.',
  'Holt-Winters ETS': 'Exponential smoothing with level, trend and seasonality components.',
  SARIMA: 'Seasonal ARIMA: autoregressive and moving-average terms on the differenced series with a seasonal component.',
}
export default function ModelLab() {
  const s = useApi<ModelResp>('/model-performance'); const [m, setM] = useState<string | null>(null)
  return <Page eyebrow="Model intelligence" title="How were the predictions made, and how accurate were they?" badge={s.data} lede="Transparency page. Metrics are the validation results recorded by the analytics notebooks; nothing here is re-computed or adjusted.">
    <Async s={s} what="model performance">{d => { const svcs = [...new Set(d.comparison.map(c => c.Service))]; const sel = new Set(d.selected.map(x => `${x.Service}|${x.Model}`))
      return <>
        <Card title="Which model won for each service?" note={d.selection_rule}>
          <Chart label="WMAPE by model" height={300} option={{ tooltip: { trigger: 'axis' }, xAxis: { type: 'category', data: svcs }, yAxis: { type: 'value', name: 'WMAPE %' }, series: d.candidates.map(c => ({ name: c, type: 'bar', data: svcs.map(sv => { const r = d.comparison.find(x => x.Service === sv && x.Model === c); return r ? +r.WMAPE_Percent.toFixed(1) : null }), label: { show: true, position: 'top' } })) }} onClick={p => p.seriesName && setM(p.seriesName)} /></Card>
        <div className="grid g2" style={{ marginTop: 16 }}><Card title="Validation table"><div className="tblwrap"><table><thead><tr><th>Service</th><th>Model</th><th className="r">MAE</th><th className="r">RMSE</th><th className="r">WMAPE %</th></tr></thead><tbody>{d.comparison.map(c => { const w = sel.has(`${c.Service}|${c.Model}`); return <tr key={c.Service + c.Model} onClick={() => setM(c.Model)} style={{ cursor: 'pointer', background: w ? '#FCF2D6' : undefined }}><td>{c.Service}</td><td>{c.Model} {w && <Chip tone="good">✓ selected</Chip>}</td><td className="r num">{num(c.MAE, 2)}</td><td className="r num">{num(c.RMSE, 2)}</td><td className="r num">{num(c.WMAPE_Percent, 1)}</td></tr> })}</tbody></table></div><p className="notice">Validation: last {d.validation_days} observed days per service. Forecast horizon: {d.forecast_horizon_days} days.</p></Card>
          <Card title="Prediction pipeline">{d.pipeline.map(p => <div key={p.component} style={{ padding: '6px 0', borderBottom: '1px solid var(--line)' }}><b>{p.component}</b> — {p.model}</div>)}
            <h3 style={{ marginTop: 14 }}>{m ?? 'Click a model for its methodology'}</h3><p>{m ? EXPLAIN[m] ?? '' : 'Select a bar or table row.'}</p>
            <p className="notice">WMAPE = weighted mean absolute percentage error; lower is better. Models yield point forecasts; no prediction interval is produced.</p></Card></div></> }}</Async></Page>
}
