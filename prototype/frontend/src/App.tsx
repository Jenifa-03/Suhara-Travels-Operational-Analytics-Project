import { lazy, Suspense } from 'react'
import { Route, Routes } from 'react-router-dom'
import Shell from './layouts/Shell'
import { Loading } from './components/ui'

const P = (f: () => Promise<{ default: React.ComponentType }>) => lazy(f)
const CommandCenter = P(() => import('./pages/CommandCenter')), Demand = P(() => import('./pages/Demand')),
  Routes_ = P(() => import('./pages/RoutesPage')), RouteProfile = P(() => import('./pages/RouteProfile')),
  Capacity = P(() => import('./pages/Capacity')), Cancellations = P(() => import('./pages/Cancellations')),
  Revenue = P(() => import('./pages/Revenue')), Diagnosis = P(() => import('./pages/Diagnosis')),
  WhatIf = P(() => import('./pages/WhatIf')), Decisions = P(() => import('./pages/Decisions')),
  Models = P(() => import('./pages/ModelLab')), DataQuality = P(() => import('./pages/DataQuality')), How = P(() => import('./pages/HowItWorks'))

export default function App() {
  return <Suspense fallback={<div className="page"><Loading /></div>}><Routes><Route element={<Shell />}>
    <Route index element={<CommandCenter />} /><Route path="demand" element={<Demand />} /><Route path="routes" element={<Routes_ />} />
    <Route path="routes/:id" element={<RouteProfile />} /><Route path="capacity" element={<Capacity />} /><Route path="cancellations" element={<Cancellations />} />
    <Route path="revenue" element={<Revenue />} /><Route path="diagnosis" element={<Diagnosis />} /><Route path="whatif" element={<WhatIf />} />
    <Route path="decisions" element={<Decisions />} /><Route path="models" element={<Models />} /><Route path="data-quality" element={<DataQuality />} />
    <Route path="how-it-works" element={<How />} /><Route path="*" element={<div className="page"><h1>Page not found</h1></div>} />
  </Route></Routes></Suspense>
}
