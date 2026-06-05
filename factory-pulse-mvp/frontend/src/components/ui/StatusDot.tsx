interface StatusDotProps {
  variant: 'healthy' | 'alert' | 'offline'
  className?: string
}

export function StatusDot({ variant, className = '' }: StatusDotProps) {
  const styles = {
    healthy: 'bg-ok',
    alert: 'bg-crit animate-pulse',
    offline: 'bg-info',
  }

  return (
    <span className={`inline-block h-2 w-2 rounded-full ${styles[variant]} ${className}`} />
  )
}
