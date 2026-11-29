import { useState } from 'react'
import { Card, Page } from '../components/ui'

const STEPS: [string, string][] = [
  ['Data', 'Raw booking and cancellation exports are audited: 22,419 booking rows and 1,305 cancellation rows, with the `Number` field validated as a unique key (notebook 01).'],
  ['Cleaning', 'Excel-serial and text dates are unified, columns standardised, service names de-starred, lead time and calendar features added (notebooks 01–02). Seat counts exclude the trailing ‘N seats’ descriptor in the Seat Numbers field (32,672 seats, not 55,091).'],
  ['Coverage check', 'Only services with at least 95% observed date coverage are forecast. Three of six services fall short and are flagged, not guessed (notebook 04).'],
  ['Forecasting', 'Seasonal Naive, Holt-Winters ETS and SARIMA are validated on the last 30 observed days; the lowest-WMAPE model is refit and forecasts 30 days (notebook 04).'],
  ['Occupancy', 'Capacity is estimated from observed seat counts; expected occupancy = active seats ÷ capacity, mapped to four business states (notebooks 05, 07).'],
  ['Cancellation', 'A Random Forest predicts the cancellation rate; expected active seats = demand × (1 − rate) (notebooks 06–07).'],
  ['Revenue', 'A Random Forest predicts revenue; revenue per seat benchmarks are kept per route (notebooks 06–07).'],
  ['Benchmarking', 'Each prediction is compared with the route\'s own historical average to produce demand, occupancy, cancellation and revenue gaps (notebook 08).'],
  ['Diagnosis', 'Ordered rules classify each route-day: Capacity Pressure, Cancellation Leakage, Demand Weakness, Revenue Weakness, Strong Performance, Under-utilization, Healthy / Monitor or Mixed Signals (notebook 08).'],
  ['What-if', 'Five scenario assumptions (e.g. +10% demand for Targeted Promotion, −20% cancellations for Cancellation Intervention) are applied to the base prediction. They are assumptions, not learned effects (notebook 08).'],
  ['AI recommendation', 'The engine scores actionability and confidence and emits an action with DO / DON\'T. An optional LLM only explains this evidence; a consistency check and rule fallback protect against drift (notebooks 08–09).'],
]
export default function HowItWorks() {
  const [i, setI] = useState(0)
  return <Page eyebrow="Methodology" title="How the decision intelligence pipeline works" lede="Click any step. This page is designed for walking stakeholders and examiners through the whole chain.">
    <div className="pipe">{STEPS.map((s, k) => <span key={s[0]}><button aria-pressed={i === k} onClick={() => setI(k)}>{k + 1}. {s[0]}</button>{k < STEPS.length - 1 && <span> →</span>}</span>)}</div>
    <div className="grid g2" style={{ marginTop: 16 }}><Card title={`${i + 1}. ${STEPS[i][0]}`}><p style={{ fontSize: 15.5 }}>{STEPS[i][1]}</p></Card>
      <Card title="Runtime architecture"><div className="flow"><div className="stepbox">Notebooks → training & pre-computed artifacts (offline)</div><div className="arrow">↓</div><div className="stepbox">FastAPI: reads artifacts, applies privacy allow-list, serves aggregates</div><div className="arrow">↓</div><div className="stepbox">React UI: charts, diagnosis, what-if, decision center</div></div>
        <p className="notice">Models are never trained when a page loads. The LLM is optional and never sees customer data.</p></Card></div></Page>
}
