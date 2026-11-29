import { useCallback, useEffect, useState } from 'react'
import { ApiError, get } from '../services/api'

export interface Async<T> { data: T | null; error: ApiError | null; loading: boolean; reload: () => void }
export function useApi<T>(path: string | null): Async<T> {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [loading, setLoading] = useState(!!path)
  const [n, setN] = useState(0)
  useEffect(() => {
    if (!path) return
    let live = true; setLoading(true); setError(null)
    get<T>(path).then(d => { if (live) { setData(d); setLoading(false) } })
      .catch(e => { if (live) { setError(e instanceof ApiError ? e : new ApiError(0, 'Unexpected error')); setLoading(false) } })
    return () => { live = false }
  }, [path, n])
  return { data, error, loading, reload: useCallback(() => setN(x => x + 1), []) }
}
