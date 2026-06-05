'use client'

import { useEffect, useState } from 'react'
import { KavachLockup } from '@/components/brand/KavachLockup'
import { ThemeToggle } from '@/components/ThemeToggle'
import { ViewToggle, type ViewMode } from '@/components/ViewToggle'
import { useStore } from '@/store/useStore'

interface HeaderProps {
  view: ViewMode
  onViewChange: (v: ViewMode) => void
}

export function Header({ view, onViewChange }: HeaderProps) {
  const machines = useStore((s) => s.machines)
  const anomalies = useStore((s) => s.anomalies)
  const [time, setTime] = useState('')

  useEffect(() => {
    const fmt = () =>
      new Date().toLocaleString('en-GB', { hour12: false })

    setTime(fmt())
    const id = setInterval(() => setTime(fmt()), 1000)
    return () => clearInterval(id)
  }, [])

  const degraded = machines.filter(
    (m) => m.health === 'red' || m.health === 'yellow'
  ).length

  return (
    <header className="border-b border-hair bg-ink">
      <div className="flex items-center justify-between px-6 py-3 border-b border-white/10 flex-wrap gap-3">
        <div className="flex items-center gap-4 min-w-0">
          <KavachLockup size="sm" variant="dark" />
          <span className="text-white/30 mx-1 shrink-0" aria-hidden>/</span>
          <span className="label text-white/50 truncate">
            Solanki Polymers · Vatva · Gujarat
          </span>
        </div>

        <div className="flex items-center gap-5 shrink-0">
          <time className="data text-[11px] text-white/40 hidden sm:inline">
            {time || '\u2014'}
          </time>
          <ViewToggle mode={view} onChange={onViewChange} />
          <ThemeToggle />
        </div>
      </div>

      {view === 'ops' && (
        <div className="flex items-center gap-8 px-6 py-3 text-[12px] data overflow-x-auto">
          <StatPair label="Units" value={String(machines.length)} />
          <StatPair label="Alerts 24h" value={String(anomalies.length)} />
          <StatPair
            label="Degraded"
            value={String(degraded)}
            warn={degraded > 0}
          />
          <StatPair label="Uplink" value="MQTT / HiveMQ" />
        </div>
      )}
    </header>
  )
}

function StatPair({
  label,
  value,
  warn = false,
}: {
  label: string
  value: string
  warn?: boolean
}) {
  return (
    <div className="flex items-baseline gap-2.5 shrink-0">
      <span className="label text-white/40">{label}</span>
      <span className={`tabular ${warn ? 'text-warn' : 'text-white'}`}>
        {value}
      </span>
    </div>
  )
}
