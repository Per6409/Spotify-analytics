import axios from 'axios'


const BASE = (import.meta.env.VITE_API_BASE as string) || 'http://localhost:8000'

const client = axios.create({
  baseURL: BASE,
  withCredentials: true,
})

export async function getTop(scope: 'artists' | 'tracks', period: string, limit = 10) {
  const r = await client.get('/api/top', { params: { scope, period, limit } })
  return r.data
}

export async function getHeatmap(period: string, artist_id?: number) {
  const r = await client.get('/api/heatmap', { params: { period, artist_id } })
  return r.data
}

export { BASE as API_BASE }
