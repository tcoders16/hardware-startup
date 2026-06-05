interface BadgeProps {
  variant?: 'neutral' | 'alert' | 'success'
  children: React.ReactNode
  className?: string
}

export function Badge({ variant = 'neutral', children, className = '' }: BadgeProps) {
  const variants = {
    neutral: 'bg-elevated text-dim',
    alert: 'bg-crit text-white',
    success: 'bg-btn-solid text-btn-solid',
  }

  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-sm font-mono text-[10px] font-medium uppercase tracking-[0.18em] ${variants[variant]} ${className}`}>
      {children}
    </span>
  )
}
