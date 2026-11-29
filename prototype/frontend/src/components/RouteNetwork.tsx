import { useMemo, useState } from 'react'
import type { RouteCard } from '../types/api'
import { num } from '../utils/format'

type Metric = 'demand' | 'occupancy' | 'revenue' | 'priority'
const METRICS: { k: Metric; l: string }[] = [{ k: 'demand', l: 'Forecast demand' }, { k: 'occupancy', l: 'Occupancy' }, { k: 'revenue', l: 'Revenue' }, { k: 'priority', l: 'High-priority days' }]

export function RouteNetwork({ routes, onSelect }: { routes: RouteCard[]; onSelect: (id: string) => void }) {
  const [metric, setMetric] = useState<Metric>('demand')
  const W = 760, H = 380, hub = 'Chennai'
  const model = useMemo(() => {
    const places = [...new Set(routes.flatMap(r => [r.origin, r.destination]))].filter(p => p !== hub)
    const pos: Record<string, [number, number]> = { [hub]: [90, H / 2] }
    places.forEach((p, i) => { pos[p] = [W - 110, 50 + (i + 0.5) * ((H - 100) / Math.max(places.length, 1))] })
    const val = (r: RouteCard) => { const f = r.window ?? r.forecast; if (!f) return null
      return metric === 'demand' ? f.forecast_demand : metric === 'occupancy' ? f.avg_occupancy : metric === 'revenue' ? f.revenue : f.high_priority_days }
    const vals = routes.map(val).filter((v): v is number => v != null); const max = Math.max(...vals, 1)
    return { pos, val, max }
  }, [routes, metric])
  const label = METRICS.find(m => m.k === metric)!.l
  return <div>
    <div className="seg" role="group" aria-label="Network metric" style={{ marginBottom: 8 }}>{METRICS.map(m => <button key={m.k} aria-pressed={metric === m.k} onClick={() => setMetric(m.k)}>{m.l}</button>)}</div>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Route network, line thickness shows ${label}`} style={{ width: '100%', height: 'auto', background: '#0D1B2A', borderRadius: 6 }}>
      <defs><marker id="arr" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L8 4L0 8z" fill="#E3A008" /></marker></defs>
      {routes.map((r, idx) => {
        const a = model.pos[r.origin], b = model.pos[r.destination]; if (!a || !b) return null
        const v = model.val(r); const w = v == null ? 1.5 : 2 + (v / model.max) * 6
        const dir = r.origin === hub ? 1 : -1; const off = 22 * dir
        const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 + off
        return <g key={r.id} tabIndex={0} role="button" aria-label={`${r.service}: ${v == null ? 'not forecast, coverage limited' : `${label} ${num(v, 0)}`}`} style={{ cursor: 'pointer' }}
          onClick={() => onSelect(r.id)} onKeyDown={e => e.key === 'Enter' && onSelect(r.id)}>
          <path d={`M${a[0]} ${a[1] + off / 3} Q${mx} ${my} ${b[0]} ${b[1] + off / 3}`} fill="none" stroke={v == null ? '#5D7189' : '#E3A008'} strokeWidth={w} strokeDasharray={v == null ? '6 6' : undefined} strokeOpacity={v == null ? .8 : .85} markerEnd={v == null ? undefined : 'url(#arr)'} />
          <text x={mx} y={my + (dir > 0 ? -6 : 14)} fill="#C9D5E3" fontSize="10.5" textAnchor="middle">{v == null ? 'coverage-limited' : `${num(v, 0)}${metric === 'occupancy' ? '%' : ''}`}</text>
          <title>{r.service}{idx >= 0 ? '' : ''}</title></g>
      })}
      {Object.entries(model.pos).map(([p, [x, y]]) => <g key={p}><circle cx={x} cy={y} r={p === hub ? 15 : 9} fill={p === hub ? '#E3A008' : '#16283C'} stroke="#fff" strokeWidth="2" />
        <text x={p === hub ? x : x + 16} y={p === hub ? y + 32 : y + 4} fill="#fff" fontSize={p === hub ? 14 : 12.5} fontWeight="600" textAnchor={p === hub ? 'middle' : 'start'}>{p}</text></g>)}
    </svg>
    <p className="notice">Schematic network, not geographic. Line thickness = {label.toLowerCase()} over the selected horizon. Dashed = service not forecast (date coverage below 95%). Click a line to open its route.</p></div>
}
