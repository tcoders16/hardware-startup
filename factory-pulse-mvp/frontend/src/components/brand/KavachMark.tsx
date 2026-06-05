/**
 * KavachMark — the locked v30 brand mark.
 * DO NOT modify the SVG paths. These coordinates are locked.
 * Rendered in black (light) or white (dark). Ember accent for tilak + laddu.
 */

interface KavachMarkProps {
  size?: number
  variant?: 'light' | 'dark'
  className?: string
}

export function KavachMark({ size = 32, variant = 'light', className }: KavachMarkProps) {
  const mainStroke = variant === 'light' ? '#111111' : '#FFFFFF'
  const accentColor = '#C2410C'

  return (
    <svg
      width={size}
      height={size * 1.1}
      viewBox="0 0 100 110"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="kavach mark"
      className={className}
    >
      {/* Head outline */}
      <path
        d="M 22,34 C 22,20 34,12 50,12 C 66,12 78,20 78,36 C 88,38 92,50 86,60 C 80,68 70,68 66,60"
        fill="none"
        stroke={mainStroke}
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Left face */}
      <path
        d="M 22,34 C 20,46 24,56 32,60"
        fill="none"
        stroke={mainStroke}
        strokeWidth="2.2"
        strokeLinecap="round"
      />

      {/* Trunk spiral */}
      <path
        d="M 32,60 C 28,72 32,84 42,90 C 54,96 66,92 66,82 C 66,74 58,72 56,80"
        fill="none"
        stroke={mainStroke}
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Three tilak lines */}
      <line x1="29" y1="20" x2="35" y2="20" stroke={accentColor} strokeWidth="1.8" strokeLinecap="round" />
      <line x1="24" y1="26" x2="38" y2="26" stroke={accentColor} strokeWidth="1.8" strokeLinecap="round" />
      <line x1="22" y1="32" x2="42" y2="32" stroke={accentColor} strokeWidth="1.8" strokeLinecap="round" />

      {/* Laddu dot */}
      <circle cx="56" cy="80" r="4" fill={accentColor} />
    </svg>
  )
}
