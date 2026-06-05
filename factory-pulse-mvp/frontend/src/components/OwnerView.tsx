'use client'
/**
 * OwnerView — the radically simplified view for the factory owner persona.
 */
import { useEffect, useState } from 'react'
import { fetchAnomalies, fetchMachines, fetchWeeklySavings } from '@/lib/api'
import { useStore } from '@/store/useStore'
import type { Anomaly, Machine, WeeklySavings } from '@/lib/types'

function formatINR(n: number) {
  return n.toLocaleString('en-IN')
}

function detectedAt(t: string): string {
  const then = new Date(t)
  const now  = new Date()
  const diffMs  = now.getTime() - then.getTime()
  const diffMin = Math.round(diffMs / 60000)
  const sameDay = then.toDateString() === now.toDateString()

  const clock = sameDay
    ? then.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false })
    : then.toLocaleString('en-GB', {
        day: '2-digit', month: 'short',
        hour: '2-digit', minute: '2-digit', hour12: false,
      })

  let rel: string
  if (diffMin < 1)        rel = 'just now'
  else if (diffMin === 1) rel = '1 min ago'
  else if (diffMin < 60)  rel = `${diffMin} min ago`
  else if (diffMin < 1440) {
    const h = Math.round(diffMin / 60)
    rel = h === 1 ? '1 hour ago' : `${h} hours ago`
  } else {
    const d = Math.round(diffMin / 1440)
    rel = d === 1 ? 'yesterday' : `${d} days ago`
  }

  return `Detected ${rel} (at ${clock})`
}

function whatsappLink(anomaly: Anomaly, ownerNumber = '+919876543210') {
  const text = `${anomaly.machine_id} — ${anomaly.failure_mode ?? anomaly.reason}\n${anomaly.recommended_action ?? ''}`
  return `https://wa.me/${ownerNumber.replace(/[^0-9+]/g, '')}?text=${encodeURIComponent(text)}`
}

function StatusOverview({ machines }: { machines: Machine[] }) {
  const degraded = machines.filter((m) => m.health === 'red' || m.health === 'yellow')
  const allOK = degraded.length === 0 && machines.length > 0

  return (
    <div className="flex flex-col items-center gap-7 py-12 px-6">
      <div className="text-center">
        {allOK ? (
          <>
            <p className="text-[28px] sm:text-[36px] heading tracking-tight text-primary leading-tight">
              All machines running normally
            </p>
            <p className="text-[15px] text-dim mt-2">No action needed right now.</p>
          </>
        ) : (
          <>
            <p className="text-[28px] sm:text-[36px] heading tracking-tight text-primary leading-tight">
              {degraded.length} {degraded.length === 1 ? 'machine needs' : 'machines need'} your attention
            </p>
            <p className="text-[15px] text-dim mt-2">
              See actions below. Tap any to send to ops on WhatsApp.
            </p>
          </>
        )}
      </div>

      <div className="flex items-end gap-8 sm:gap-12">
        {machines.map((m) => {
          const dotColor = m.health === 'red'    ? 'bg-crit'
                         : m.health === 'yellow' ? 'bg-warn'
                         : m.health === 'green'  ? 'bg-ok'
                         : 'bg-info'
          return (
            <div key={m.id} className="flex flex-col items-center gap-3">
              <span
                className={`block h-14 w-14 sm:h-16 sm:w-16 rounded-full ${dotColor} ${m.health === 'red' ? 'animate-pulse' : ''}`}
              />
              <span className="text-[13px] text-primary font-medium">{m.name}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function SavingsCard({ savings }: { savings: WeeklySavings | null }) {
  if (!savings) return null

  return (
    <div className="border border-hair bg-surface rounded-md px-8 py-10 text-center">
      <p className="label mb-4">This week, Kavach saved you</p>
      <div className="flex items-baseline justify-center gap-2">
        <span className="font-mono text-3xl text-mute font-light">₹</span>
        <span className="font-mono text-6xl sm:text-7xl font-light tracking-tight text-primary tabular">
          {formatINR(savings.total_inr)}
        </span>
      </div>
      <p className="text-[13px] text-dim mt-5">
        {savings.alert_count} {savings.alert_count === 1 ? 'problem' : 'problems'} caught early ·
        {' '}~₹<span className="font-mono">{formatINR(Math.round((savings.total_inr / 7) * 30))}</span>/month at this rate
      </p>
    </div>
  )
}

function ActionCard({ anomaly, machineName, ownerWhatsApp }: {
  anomaly: Anomaly
  machineName: string
  ownerWhatsApp: string
}) {
  const isCritical = anomaly.severity === 'critical' || anomaly.severity === 'high'

  return (
    <div
      className="border bg-surface rounded-md p-6"
      style={{
        borderColor: isCritical
          ? 'color-mix(in srgb, var(--crit) 35%, transparent)'
          : 'color-mix(in srgb, var(--warn) 30%, transparent)'
      }}
    >
      <div className="flex items-baseline justify-between gap-3 mb-1">
        <div className="flex items-baseline gap-3 min-w-0">
          <span className="text-[15px] text-primary font-medium shrink-0">{machineName}</span>
          <span className="data text-[10px] text-mute shrink-0">{anomaly.machine_id}</span>
          <span className="text-[13px] text-dim truncate">{anomaly.failure_mode ?? 'Issue detected'}</span>
        </div>
        {anomaly.time_to_failure_hours !== null && anomaly.time_to_failure_hours !== undefined && (
          <span className="text-[12px] text-warn data shrink-0">
            {anomaly.time_to_failure_hours === 0
              ? 'now'
              : anomaly.time_to_failure_hours <= 24
                ? `in ~${anomaly.time_to_failure_hours}h`
                : `in ~${Math.round(anomaly.time_to_failure_hours / 24)}d`}
          </span>
        )}
      </div>

      <p className="text-[11px] text-mute mb-3 font-mono">{detectedAt(anomaly.timestamp)}</p>

      {anomaly.recommended_action && (
        <p className="text-[15px] leading-relaxed text-primary mb-5">
          {anomaly.recommended_action}
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <a
          href={whatsappLink(anomaly, ownerWhatsApp)}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-2 bg-btn-solid text-btn-solid rounded-sm px-5 py-3 text-[13px] font-medium tracking-wide transition-colors"
        >
          Send to ops on WhatsApp
        </a>
        <button
          className="inline-flex items-center gap-2 border border-hair-strong text-primary rounded-sm px-5 py-3 text-[13px] tracking-wide hover:text-dim transition-colors"
          type="button"
        >
          Mark as handled
        </button>
        {anomaly.estimated_savings_inr && anomaly.estimated_savings_inr > 0 ? (
          <span className="inline-flex items-center text-[12px] text-dim px-3 py-3 data tabular">
            ₹{formatINR(anomaly.estimated_savings_inr)} at risk
          </span>
        ) : null}
      </div>
    </div>
  )
}

export function OwnerView() {
  const machines       = useStore((s) => s.machines)
  const setMachines    = useStore((s) => s.setMachines)
  const setAnomalies   = useStore((s) => s.setAnomalies)
  const anomalies      = useStore((s) => s.anomalies)

  const [savings, setSavings] = useState<WeeklySavings | null>(null)
  const ownerWhatsApp = '+919876543210'

  useEffect(() => {
    fetchMachines().then(setMachines).catch(console.error)
    fetchAnomalies().then(setAnomalies).catch(console.error)
    fetchWeeklySavings().then(setSavings).catch(console.error)

    const id = setInterval(() => {
      fetchWeeklySavings().then(setSavings).catch(console.error)
    }, 60000)
    return () => clearInterval(id)
  }, [setMachines, setAnomalies])

  const urgent = [...anomalies]
    .sort((a, b) => {
      const sev = { critical: 4, high: 3, medium: 2, low: 1 }
      return (sev[b.severity] ?? 0) - (sev[a.severity] ?? 0)
    })
    .slice(0, 2)

  return (
    <div className="max-w-3xl mx-auto px-4 py-6 sm:py-10 flex flex-col gap-6">

      <StatusOverview machines={machines} />

      <SavingsCard savings={savings} />

      {urgent.length > 0 && (
        <section className="flex flex-col gap-4">
          <div className="flex items-baseline justify-between px-1">
            <span className="label">Action needed</span>
            <span className="text-[12px] text-dim font-mono"><span className="font-mono">{anomalies.length}</span> total alerts</span>
          </div>
          {urgent.map((a) => {
            const m = machines.find((x) => x.id === a.machine_id)
            return (
              <ActionCard
                key={a.id}
                anomaly={a}
                machineName={m?.name ?? a.machine_id}
                ownerWhatsApp={ownerWhatsApp}
              />
            )
          })}
        </section>
      )}

    </div>
  )
}
