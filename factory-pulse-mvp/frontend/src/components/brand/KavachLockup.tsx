/**
 * KavachLockup — SF startup-style logo lockup.
 *
 * Mark centered inside a uniform rounded-square container,
 * "kavach" wordmark aligned beside it. Clean, geometric, precise.
 *
 * Container radius is ~22% of box size (iOS squircle proportion).
 * Wordmark is always lowercase JetBrains Mono 500.
 */
import { KavachMark } from './KavachMark'

interface KavachLockupProps {
  orientation?: 'horizontal' | 'stacked'
  size?: 'sm' | 'md' | 'lg'
  variant?: 'light' | 'dark'
  className?: string
}

const sizeMap = {
  sm: { mark: 18, box: 30, text: '14px', gap: '8px', radius: '7px' },
  md: { mark: 26, box: 44, text: '20px', gap: '12px', radius: '10px' },
  lg: { mark: 40, box: 64, text: '32px', gap: '16px', radius: '14px' },
} as const

export function KavachLockup({
  orientation = 'horizontal',
  size = 'md',
  variant = 'dark',
  className,
}: KavachLockupProps) {
  const s = sizeMap[size]
  const isStacked = orientation === 'stacked'

  const boxBg = variant === 'dark' ? '#FFFFFF' : '#111111'
  const markVariant = variant === 'dark' ? 'light' : 'dark'
  const wordColor = variant === 'dark' ? '#FFFFFF' : '#111111'

  return (
    <div
      className={className}
      style={{
        display: 'inline-flex',
        flexDirection: isStacked ? 'column' : 'row',
        alignItems: 'center',
        gap: s.gap,
      }}
    >
      <div
        style={{
          width: s.box,
          height: s.box,
          backgroundColor: boxBg,
          borderRadius: s.radius,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          flexShrink: 0,
        }}
      >
        <KavachMark size={s.mark} variant={markVariant} />
      </div>
      <span
        style={{
          fontFamily: "var(--font-mono, 'JetBrains Mono'), 'SF Mono', ui-monospace, monospace",
          fontWeight: 500,
          fontSize: s.text,
          letterSpacing: '-0.04em',
          color: wordColor,
          lineHeight: 1,
        }}
      >
        kavach
      </span>
    </div>
  )
}
