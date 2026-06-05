'use client'
import { useEffect, useState } from 'react'
import { fetchWeeklySavings } from '@/lib/api'
import { useStore } from '@/store/useStore'
import type { WeeklySavings } from '@/lib/types'

function formatINR(n: number) {
  return n.toLocaleString('en-IN')
}

export function SavingsHero() {
  const [data, setData] = useState<WeeklySavings | null>(null)

  const anomalyCount = useStore((s) => s.anomalies.length)

  useEffect(() => {
    fetchWeeklySavings().then(setData).catch(console.error)
    const interval = setInterval(() => {
      fetchWeeklySavings().then(setData).catch(console.error)
    }, 30000)
    return () => clearInterval(interval)
  }, [anomalyCount])

  const total       = data?.total_inr ?? 0
  const alertCount  = data?.alert_count ?? 0
  const monthly     = data ? Math.round((total / 7) * 30) : 0
  const breakdown   = data?.breakdown ?? []

  return (
    <div className="border border-hair bg-surface rounded-md">
      {/* Header bar */}
      <div className="flex items-center justify-between border-b border-hair px-6 py-3">
        <div className="flex items-center gap-2.5">
          <span className="h-2 w-2 rounded-full bg-ok" />
          <span className="label">Savings · 7-day rolling</span>
        </div>
        <span className="data text-[10px] text-mute">
          {data ? `${alertCount} EVENTS` : '—'}
        </span>
      </div>

      {/* Main panel */}
      <div className="grid grid-cols-1 md:grid-cols-[1fr_2fr]">

        {/* Hero number */}
        <div className="border-b md:border-b-0 md:border-r border-hair px-7 py-7">
          <div className="label mb-3">Prevented loss</div>
          <div className="data flex items-baseline gap-1.5">
            <span className="text-mute text-3xl font-light font-mono">₹</span>
            <span className="text-5xl font-light tracking-tight text-primary tabular font-mono">
              {formatINR(total)}
            </span>
          </div>
          <div className="mt-5 flex flex-col gap-1">
            <span className="label">Projected monthly</span>
            <span className="data text-[13px] text-dim">₹{formatINR(monthly)}</span>
          </div>
        </div>

        {/* Breakdown table */}
        <div className="px-6 py-5">
          <div className="grid grid-cols-[auto_1fr_auto] gap-x-5 gap-y-2.5 items-center">
            <div className="label">ID</div>
            <div className="label">Failure mode</div>
            <div className="label text-right">Value</div>

            {breakdown.length === 0 ? (
              <div className="col-span-3 text-[12px] text-mute italic mt-2">
                no events in window
              </div>
            ) : (
              breakdown.slice(0, 5).map((item, i) => (
                <FragmentRow
                  key={i}
                  id={item.machine_id}
                  mode={item.failure_mode ?? item.rule_triggered ?? 'unknown'}
                  count={item.count}
                  value={item.total_inr}
                />
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function FragmentRow({ id, mode, count, value }: {
  id: string
  mode: string
  count: number
  value: number
}) {
  return (
    <>
      <span className="data text-[12px] text-dim">{id}</span>
      <span className="text-[12px] text-primary truncate">
        {mode}
        {count > 1 && <span className="text-mute ml-1.5 font-mono">×{count}</span>}
      </span>
      <span className="data text-[12px] text-primary text-right tabular">
        ₹{value.toLocaleString('en-IN')}
      </span>
    </>
  )
}
