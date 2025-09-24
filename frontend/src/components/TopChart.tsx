import React, { useEffect, useState } from 'react'
import Plot from 'react-plotly.js'
import { getTop } from '../lib/api'
import axios from 'axios'


type TopChartProps = { scope: 'artists' | 'tracks', period: string }

type ChartState = {
  labels: string[],
  values: number[],
  loading: boolean,
  error: string | null,
}

const initialState: ChartState = {
  labels: [],
  values: [],
  loading: true,
  error: null,
}

export default function TopChart({ scope, period }: TopChartProps) {
  const [state, setState] = useState<ChartState>(initialState)

  useEffect(() => {
    let cancelled = false
    setState(prev => ({ ...prev, loading: true, error: null }))
    getTop(scope, period, 10)
      .then(data => {
        if (cancelled) return
        if (scope === 'artists') {
          setState({
            labels: data.items.map((x: any) => x.name),
            values: data.items.map((x: any) => x.count),
            loading: false,
            error: null,
          })
        } else {
          setState({
            labels: data.items.map((x: any) => `${x.track} — ${x.artist}`),
            values: data.items.map((x: any) => x.count),
            loading: false,
            error: null,
          })
        }
      })
      .catch(err => {
        if (cancelled) return
        let message = 'Kunne ikke hente toplytninger lige nu.'
        if (axios.isAxiosError(err) && err.response?.status === 401) {
          message = 'Du skal logge ind med Spotify før vi kan vise data.'
        }
        setState(prev => ({ ...prev, loading: false, error: message }))
      })
    return () => {
      cancelled = true
    }
  }, [scope, period])

  if (state.error) {
    return <div className="text-sm text-red-400" aria-live="polite">{state.error}</div>
  }

  if (state.loading) {
    return <div className="text-sm text-zinc-400" aria-live="polite">Indlæser toplytninger…</div>
  }

  return (
    <Plot
      data={[{ type: 'bar', x: state.values, y: state.labels, orientation: 'h' }]}
      layout={{ autosize: true, margin: { l: 120, r: 20, t: 10, b: 30 } }}
      style={{ width: '100%', height: 380 }}
      useResizeHandler
      config={{ displayModeBar: false }}
    />
  )
}
