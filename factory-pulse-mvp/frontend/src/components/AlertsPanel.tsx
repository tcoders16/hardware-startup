'use client'
/**
 * AlertsPanel — plain-language alerts for the factory owner.
 */
import { useStore } from '@/store/useStore'
import type { Anomaly } from '@/lib/types'

const sevDot = {
  critical: 'bg-crit',
  high:     'bg-crit',
  medium:   'bg-warn',
  low:      'bg-info',
}

const sevColor = {
  critical: 'text-crit',
  high:     'text-crit',
  medium:   'text-warn',
  low:      'text-dim',
}

const PLAIN_TITLE: Record<string, string> = {
  hydraulic_pressure_max:   'Pressure too high',
  hydraulic_pressure_trend: 'Pump weakening',
  cycle_time_drift:         'Running slow',
  mold_temp_out_of_band:    'Mold temperature off',
  unexpected_stop:          'Machine stopped',
  alarm_codes:              'Machine alarm',
}

function plainTitle(a: Anomaly): string {
  if (a.rule_triggered && PLAIN_TITLE[a.rule_triggered]) return PLAIN_TITLE[a.rule_triggered]
  return a.failure_mode ?? 'Issue detected'
}

function plainTime(hours?: number | null): string | null {
  if (hours === null || hours === undefined) return null
  if (hours === 0)   return 'happening now'
  if (hours === 1)   return 'in 1 hour'
  if (hours <= 24)   return `in ${hours} hours`
  const days = Math.round(hours / 24)
  if (days === 1)    return 'in 1 day'
  if (days <= 7)     return `in ${days} days`
  return `in ${Math.round(days / 7)} weeks`
}

function relativeTime(t: string): string {
  const then = new Date(t)
  const now = new Date()
  const diffMs = now.getTime() - then.getTime()
  const diffMin = Math.round(diffMs / 60000)
  if (diffMin < 1)   return 'just now'
  if (diffMin === 1) return '1 min ago'
  if (diffMin < 60)  return `${diffMin} min ago`
  const diffHr = Math.round(diffMin / 60)
  if (diffHr === 1)  return '1 hour ago'
  if (diffHr < 24)   return `${diffHr} hours ago`
  const diffDay = Math.round(diffHr / 24)
  if (diffDay === 1) return 'yesterday'
  return `${diffDay} days ago`
}

function clockTime(t: string): string {
  const then = new Date(t)
  const now = new Date()
  const sameDay = then.toDateString() === now.toDateString()
  if (sameDay) {
    return then.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false })
  }
  return then.toLocaleString('en-GB', {
    day: '2-digit', month: 'short',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })
}

function AlertRow({ a, machineName }: { a: Anomaly; machineName: string }) {
  const sev = a.severity as keyof typeof sevDot
  const eta = plainTime(a.time_to_failure_hours)

  return (
    <div className="border-b border-hair px-6 py-5 row-hover transition-colors">
      <div className="flex items-start gap-4">
        <span className={`h-2 w-2 rounded-full ${sevDot[sev]} mt-2 shrink-0 ${a.severity === 'critical' ? 'animate-pulse' : ''}`} />

        <div className="flex-1 min-w-0">
          <div className="flex items-baseline justify-between gap-4 flex-wrap">
            <div className="flex items-baseline gap-2.5 min-w-0">
              <span className="text-[14px] text-primary font-medium">{machineName}</span>
              <span className="text-mute">·</span>
              <span className={`text-[14px] ${sevColor[sev]} font-medium`}>{plainTitle(a)}</span>
            </div>
            {eta && (
              <span className={`text-[12px] font-mono ${sevColor[sev]}`}>
                {eta}
              </span>
            )}
          </div>

          {a.recommended_action && (
            <p className="text-[13px] text-dim leading-relaxed mt-2">
              {a.recommended_action}
            </p>
          )}

          <div className="flex items-center gap-4 mt-3 text-[11px] flex-wrap">
            {a.estimated_savings_inr && a.estimated_savings_inr > 0 ? (
              <span className="text-primary tabular font-mono">
                Saved you ₹{a.estimated_savings_inr.toLocaleString('en-IN')}
              </span>
            ) : null}
            <span className="text-mute ml-auto">
              {relativeTime(a.timestamp)}
              <span className="text-faint ml-2 data">{clockTime(a.timestamp)}</span>
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}

export function AlertsPanel() {
  const anomalies = useStore((s) => s.anomalies)
  const machines  = useStore((s) => s.machines)

  const seen = new Set<string>()
  const deduped = anomalies.filter((a) => {
    const key = `${a.machine_id}:${a.rule_triggered}`
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })

  return (
    <div className="border border-hair bg-surface rounded-md flex flex-col">
      <div className="flex items-center justify-between px-6 py-4 border-b border-hair">
        <span className="text-[14px] text-primary font-medium">Recent issues</span>
        <span className="font-mono text-[11px] text-mute">
          {deduped.length} {deduped.length === 1 ? 'issue' : 'issues'}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto">
        {deduped.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 gap-2">
            <span className="h-2 w-2 rounded-full bg-ok" />
            <span className="text-[13px] text-dim">No issues right now</span>
          </div>
        ) : (
          deduped.map((a) => {
            const m = machines.find((x) => x.id === a.machine_id)
            return <AlertRow key={a.id} a={a} machineName={m?.name ?? a.machine_id} />
          })
        )}
      </div>
    </div>
  )
}
