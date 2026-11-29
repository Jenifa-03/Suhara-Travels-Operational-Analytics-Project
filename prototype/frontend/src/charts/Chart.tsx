import { useEffect, useRef } from 'react'
import type { EChartsOption, ECharts } from 'echarts'

export const PALETTE = ['#0D1B2A', '#E3A008', '#0F7B78', '#B8341F', '#2C5B8F', '#7A5C9E']
const base: EChartsOption = {
  color: PALETTE, textStyle: { fontFamily: 'IBM Plex Sans, sans-serif', color: '#0D1B2A' }, animationDuration: 350,
  grid: { left: 44, right: 16, top: 34, bottom: 30, containLabel: true }, tooltip: { trigger: 'axis', confine: true },
  legend: { top: 0, textStyle: { color: '#5B6675' }, icon: 'roundRect', itemHeight: 8 },
}

export function Chart({ option, height = 280, label, onClick }: { option: Record<string, unknown>; height?: number; label: string; onClick?: (p: { name?: string; seriesName?: string }) => void }) {
  const el = useRef<HTMLDivElement>(null); const inst = useRef<ECharts | null>(null)
  useEffect(() => {
    let dead = false; let ro: ResizeObserver | undefined
    import('echarts').then(ec => {
      if (dead || !el.current) return
      inst.current = ec.init(el.current, undefined, { renderer: 'canvas' })
      inst.current.setOption({ ...base, ...option } as EChartsOption, true)
      if (onClick) inst.current.on('click', p => onClick(p as { name?: string; seriesName?: string }))
      ro = new ResizeObserver(() => inst.current?.resize()); ro.observe(el.current)
    })
    return () => { dead = true; ro?.disconnect(); inst.current?.dispose(); inst.current = null }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [option])
  return <div ref={el} role="img" aria-label={label} style={{ height, width: '100%' }} />
}
