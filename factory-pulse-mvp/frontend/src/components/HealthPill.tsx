type Health = 'green' | 'yellow' | 'red' | 'unknown'

const dot: Record<Health, string> = {
  green:   'bg-ok',
  yellow:  'bg-warn',
  red:     'bg-crit',
  unknown: 'bg-info',
}

const label: Record<Health, string> = {
  green:   'NOMINAL',
  yellow:  'WATCH',
  red:     'CRITICAL',
  unknown: 'OFFLINE',
}

const text: Record<Health, string> = {
  green:   'text-primary',
  yellow:  'text-warn',
  red:     'text-crit',
  unknown: 'text-mute',
}

export function HealthPill({ health }: { health: Health }) {
  return (
    <span className={`inline-flex items-center gap-2 ${text[health]}`}>
      <span className={`h-2 w-2 rounded-full ${dot[health]} ${health === 'red' ? 'animate-pulse' : ''}`} />
      <span className="font-mono text-[10px] tracking-[0.18em] font-medium">{label[health]}</span>
    </span>
  )
}
