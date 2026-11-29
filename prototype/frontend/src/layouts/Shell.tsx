import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { FiltersProvider, useFilters } from '../hooks/filters'
import { useApi } from '../hooks/useApi'
import type { Health, RouteCard } from '../types/api'
import { EvidenceProvider } from '../components/EvidenceDrawer'
import { DataBadge } from '../components/ui'
import { isDemoForced, setDemoForced, STATIC_DEMO } from '../services/api'

const NAV: [string, string, string, string?][] = [
  ['/', '◉', 'Command Center', 'Decide'], ['/decisions', '✦', 'AI Decision Center'], ['/whatif', '⇄', 'What-if Simulator'],
  ['/diagnosis', '⚕', 'Business Diagnosis', 'Understand'], ['/routes', '⛗', 'Route Intelligence'], ['/demand', '↗', 'Demand Intelligence'],
  ['/capacity', '▤', 'Capacity & Occupancy'], ['/cancellations', '⌇', 'Cancellations'], ['/revenue', '₹', 'Revenue'],
  ['/models', '∑', 'Model Lab', 'Transparency'], ['/data-quality', '✓', 'Data Quality'], ['/how-it-works', '⇢', 'How it works'],
]

export function Logo() {
  return <svg width="38" height="38" viewBox="0 0 38 38" aria-hidden><rect width="38" height="38" rx="8" fill="#E3A008" /><path d="M7 26c7 0 6-14 12-14s5 14 12 14" fill="none" stroke="#0D1B2A" strokeWidth="3.4" strokeLinecap="round" /><circle cx="7" cy="26" r="2.4" fill="#0D1B2A" /><circle cx="31" cy="26" r="2.4" fill="#0D1B2A" /></svg>
}

function Top({ health }: { health: Health | null }) {
  const { horizon, setHorizon, route, setRoute } = useFilters(); const loc = useLocation(); const nav = useNavigate()
  const routes = useApi<{ routes: RouteCard[] }>('/routes'); const [pal, setPal] = useState(false)
  const cur = NAV.find(n => n[0] === loc.pathname) ?? NAV[0]
  useEffect(() => { const k = (e: KeyboardEvent) => { if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setPal(true) } if (e.key === 'Escape') setPal(false) }; window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k) }, [])
  return <><div className="top">
    <div className="crumbs">Suhara Decision Intelligence / <b>{loc.pathname.startsWith('/routes/') ? 'Route Intelligence / Profile' : cur[2]}</b></div>
    <div className="seg" role="group" aria-label="Forecast horizon">{[[7, 'Next 7 days'], [14, '14 days'], [30, '30 days']].map(([n, l]) => <button key={n} aria-pressed={horizon === n} onClick={() => setHorizon(n as number)}>{l}</button>)}</div>
    <label className="sr" htmlFor="rt">Route</label>
    <select id="rt" value={route} onChange={e => setRoute(e.target.value)}><option value="all">All routes</option>{routes.data?.routes.filter(r => r.forecast_eligible).map(r => <option key={r.id} value={r.id}>{r.service}</option>)}</select>
    <button className="btn ghost sm" onClick={() => setPal(true)} aria-label="Open command search">⌘K Search</button>
    <DataBadge d={health} />
  </div>
  {pal && <><div className="scrim" onClick={() => setPal(false)} /><div className="pal" role="dialog" aria-label="Command search"><PalContent close={() => setPal(false)} go={(p: string) => { nav(p); setPal(false) }} routes={routes.data?.routes ?? []} /></div></>}</>
}
function PalContent({ close, go, routes }: { close: () => void; go: (p: string) => void; routes: RouteCard[] }) {
  const [q, setQ] = useState('')
  const items = [...NAV.map(n => ({ l: n[2], p: n[0] })), ...routes.map(r => ({ l: `Route: ${r.service}`, p: `/routes/${r.id}` }))].filter(i => i.l.toLowerCase().includes(q.toLowerCase()))
  return <><input type="search" autoFocus placeholder="Jump to a page or route…" value={q} onChange={e => setQ(e.target.value)} style={{ width: '100%', marginBottom: 6 }} aria-label="Search" onKeyDown={e => e.key === 'Enter' && items[0] && go(items[0].p)} />
    {items.slice(0, 8).map(i => <button key={i.p} onClick={() => go(i.p)}>{i.l}</button>)}<button onClick={close} style={{ color: 'var(--muted)' }}>Esc to close</button></>
}

export default function Shell() {
  const health = useApi<Health>('/health')
  const h = health.data; const demo = isDemoForced()
  return <FiltersProvider><EvidenceProvider>
    <div className="app">
      <nav className="side" aria-label="Primary">
        <NavLink to="/" className="brand"><Logo /><div><b>SUHARA</b><small>Decision Intelligence</small></div></NavLink>
        {NAV.map(n => <div key={n[0]}>{n[3] && <div className="navgrp">{n[3]}</div>}<NavLink to={n[0]} end={n[0] === '/'} className="nav"><span className="ico" aria-hidden>{n[1]}</span><span className="lbl">{n[2]}</span></NavLink></div>)}
        <div className="foot">From operational data to actionable travel decisions.<br />{demo && !STATIC_DEMO && <button className="btn sm amber" style={{ marginTop: 8 }} onClick={() => { setDemoForced(false); location.reload() }}>Exit demo mode</button>}</div>
      </nav>
      <div className="main">
        <Top health={h} />
        {(demo || h?.mode === 'DEMO') && <div className="banner" role="status"><b>DEMO MODE</b> All numbers are synthetic sample data with fictional routes — not Suhara business results.</div>}
        <main><Outlet /></main>
      </div>
    </div></EvidenceProvider></FiltersProvider>
}
