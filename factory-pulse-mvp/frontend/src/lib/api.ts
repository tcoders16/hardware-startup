import type { Anomaly, Machine, Reading, WeeklySavings } from './types'

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'

export async function fetchMachines(): Promise<Machine[]> {
  const r = await fetch(`${BASE}/api/machines/`, { cache: 'no-store' })
  if (!r.ok) throw new Error('fetchMachines failed')
  return r.json()
}

export async function fetchTelemetry(machineId: string, limit = 60): Promise<Reading[]> {
  const r = await fetch(`${BASE}/api/machines/${machineId}/telemetry?limit=${limit}`, { cache: 'no-store' })
  if (!r.ok) throw new Error('fetchTelemetry failed')
  return r.json()
}

export async function fetchAnomalies(limit = 30): Promise<Anomaly[]> {
  const r = await fetch(`${BASE}/api/anomalies/?limit=${limit}`, { cache: 'no-store' })
  if (!r.ok) throw new Error('fetchAnomalies failed')
  return r.json()
}

export async function fetchWeeklySavings(): Promise<WeeklySavings> {
  const r = await fetch(`${BASE}/api/savings/weekly`, { cache: 'no-store' })
  if (!r.ok) throw new Error('fetchWeeklySavings failed')
  return r.json()
}

export async function sendChat(message: string, sessionId = 'default'): Promise<{ reply: string }> {
  const r = await fetch(`${BASE}/api/chat/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })
  if (!r.ok) throw new Error('sendChat failed')
  return r.json()
}

export function wsUrl(): string {
  const base = BASE.replace(/^http/, 'ws')
  return `${base}/ws/live`
}
