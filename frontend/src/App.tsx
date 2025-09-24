import React from 'react'
import Heatmap from './components/Heatmap'
import TopChart from './components/TopChart'
import { API_BASE } from './lib/api'


export default function App() {
  const loginUrl = `${API_BASE}/auth/login`

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 p-6 space-y-6">
      <header className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-2xl font-bold">Spotify Tracker — Dashboard</h1>
          <div className="text-sm opacity-70">V1 · week view</div>
        </div>
        <a
          href={loginUrl}
          className="inline-flex items-center justify-center rounded-full bg-emerald-500 px-4 py-2 text-sm font-medium text-emerald-950 transition hover:bg-emerald-400"
        >
          Link Spotify konto
        </a>
      </header>
      <section className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <div className="bg-zinc-900 rounded-2xl p-4 shadow-lg">
          <h2 className="text-lg mb-2">Top Artists (week)</h2>
          <TopChart scope="artists" period="week" />
        </div>
        <div className="bg-zinc-900 rounded-2xl p-4 shadow-lg">
          <h2 className="text-lg mb-2">Listening Heatmap (week)</h2>
          <Heatmap period="week" />
        </div>
      </section>
    </div>
  )
}
