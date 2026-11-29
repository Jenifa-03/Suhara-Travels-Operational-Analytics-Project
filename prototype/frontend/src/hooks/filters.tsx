import { createContext, useContext, useState, type ReactNode } from 'react'

interface F { horizon: number; setHorizon: (n: number) => void; route: string; setRoute: (r: string) => void }
const Ctx = createContext<F>({ horizon: 30, setHorizon: () => {}, route: 'all', setRoute: () => {} })
export function FiltersProvider({ children }: { children: ReactNode }) {
  const [horizon, setHorizon] = useState(30); const [route, setRoute] = useState('all')
  return <Ctx.Provider value={{ horizon, setHorizon, route, setRoute }}>{children}</Ctx.Provider>
}
export const useFilters = () => useContext(Ctx)
