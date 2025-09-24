import React, { useEffect, useState } from 'react'
import Plot from 'react-plotly.js'
import { getHeatmap } from '../lib/api'
import axios from 'axios'


const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const hours = Array.from({ length: 24 }, (_, i) => `${i}:00`)

const emptyGrid = () => Array.from({ length: 7 }, () => Array(24).fill(0))

type HeatmapState = {
  z: number[][],
  loading: boolean,
  error: string | null,
}

export default function Heatmap({ period }: { period: string }) {
  const [state, setState] = useState<HeatmapState>({ z: emptyGrid(), loading: true, error: null })

  useEffect(() => {
    let cancelled = false
    setState(prev => ({ ...prev, loading: true, error: null }))
    getHeatmap(period)
      .then(data => {
        if (cancelled) return
        setState({ z: data.z, loading: false, error: null })
      })
      .catch(err => {
        if (cancelled) return
        let message = 'Kunne ikke hente heatmap data.'
        if (axios.isAxiosError(err) && err.response?.status === 401) {
          message = 'Log ind med Spotify for at se heatmap.'
        }
        setState(prev => ({ ...prev, loading: false, error: message }))
      })
    return () => {
      cancelled = true
    }
  }, [period])

  if (state.error) {
    return <div className="text-sm text-red-400" aria-live="polite">{state.error}</div>
  }

  if (state.loading) {
    return <div className="text-sm text-zinc-400" aria-live="polite">Indlæser heatmap…</div>
  }

  return (
    <Plot
      data={[{ z: state.z, x: hours, y: weekdays, type: 'heatmap' }]}
      layout={{ autosize: true, margin: { l: 60, r: 10, t: 10, b: 40 } }}
      style={{ width: '100%', height: 380 }}
      useResizeHandler
      config={{ displayModeBar: false }}
    />
  )
}
