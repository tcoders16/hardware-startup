interface MetricProps {
  label: string
  value: string
  unit?: string
  className?: string
}

export function Metric({ label, value, unit, className = '' }: MetricProps) {
  return (
    <div className={className}>
      <span className="block font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-mute mb-1">
        {label}
      </span>
      <span className="font-mono text-3xl font-medium text-primary leading-none">
        {value}
        {unit && (
          <span className="text-mute text-lg ml-1">{unit}</span>
        )}
      </span>
    </div>
  )
}
