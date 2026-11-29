export const num = (v: number | null | undefined, d = 0) => v == null ? '—' : v.toLocaleString('en-IN', { maximumFractionDigits: d, minimumFractionDigits: d })
export const pct = (v: number | null | undefined, d = 1) => v == null ? '—' : `${num(v, d)}%`
export const signed = (v: number | null | undefined, d = 1, unit = '%') => v == null ? '—' : `${v > 0 ? '+' : ''}${num(v, d)}${unit === 'pp' ? ' pp' : unit}`
export const inr = (v: number | null | undefined) => v == null ? '—' : `₹${num(v)}`
export const inrK = (v: number | null | undefined) => v == null ? '—' : v >= 1e5 ? `₹${num(v / 1e5, 2)} L` : `₹${num(v)}`
export const dateShort = (s: string) => new Date(s + 'T00:00:00').toLocaleDateString('en-GB', { day: '2-digit', month: 'short' })
export const dateLong = (s: string) => new Date(s + 'T00:00:00').toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })

export const PRIORITY_RANK: Record<string, number> = { 'High Priority': 3, 'Medium Priority': 2, 'Low Priority': 1, Monitor: 0 }
export const priorityIcon: Record<string, string> = { 'High Priority': '▲▲', 'Medium Priority': '▲', 'Low Priority': '●', Monitor: '○' }
export const diagTone = (d: string): 'bad' | 'warn' | 'good' | 'info' =>
  ['Capacity Pressure', 'Demand Weakness', 'Revenue Weakness', 'Cancellation Leakage'].includes(d) ? 'bad'
  : ['Mixed Signals', 'Under-utilization'].includes(d) ? 'warn' : ['Strong Performance', 'Healthy / Monitor'].includes(d) ? 'good' : 'info'
export const diagIcon = (d: string) => ({ 'Capacity Pressure': '⛶', 'Demand Weakness': '↘', 'Revenue Weakness': '₹↓', 'Cancellation Leakage': '⌇', 'Strong Performance': '★', 'Healthy / Monitor': '✓', 'Under-utilization': '◔', 'Mixed Signals': '≈' } as Record<string, string>)[d] ?? '•'
export const stateColor: Record<string, string> = { 'Under-utilization': '#7A8CA5', 'Moderate Utilization': '#2F8F83', 'High Utilization': '#D9A21B', 'Capacity Pressure': '#C2412D' }
