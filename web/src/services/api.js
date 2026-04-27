const BASE = '/api'

export async function fetchSources() {
  const res = await fetch(`${BASE}/sources/`)
  if (!res.ok) throw new Error('Errore nel recupero delle sorgenti')
  return res.json()
}

export async function fetchCurrentCount() {
  const res = await fetch(`${BASE}/counts/current`)
  if (!res.ok) throw new Error('Errore nel recupero del conteggio')
  return res.json()
}

export async function fetchHistory({ fromDt, toDt, limit = 200 } = {}) {
  const params = new URLSearchParams()
  if (fromDt) params.set('from_dt', fromDt)
  if (toDt) params.set('to_dt', toDt)
  params.set('limit', limit)
  const res = await fetch(`${BASE}/counts/history?${params}`)
  if (!res.ok) throw new Error('Errore nel recupero dello storico')
  return res.json()
}
