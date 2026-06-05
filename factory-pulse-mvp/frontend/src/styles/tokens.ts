/**
 * Kavach design tokens — single source of truth.
 * Black, white, and shades of gray. Ember orange for alerts only.
 */

export const colors = {
  ink: '#111111',
  inkHover: '#000000',
  white: '#FFFFFF',
  gray50: '#FAFAFA',
  gray100: '#F5F5F5',
  gray200: '#E5E5E5',
  gray300: '#D4D4D4',
  gray400: '#A3A3A3',
  gray500: '#737373',
  gray600: '#525252',
  gray700: '#404040',
  gray800: '#262626',
  gray900: '#171717',
  ember: '#C2410C',
} as const

export const fonts = {
  sans: "'Geist Sans', 'Inter', -apple-system, system-ui, sans-serif",
  body: "'Inter', -apple-system, system-ui, sans-serif",
  mono: "'JetBrains Mono', 'SF Mono', 'Söhne Mono', ui-monospace, monospace",
} as const

export const spacing = [4, 8, 12, 16, 24, 32, 48, 64, 96, 128] as const

export const radius = {
  small: '4px',
  medium: '8px',
  large: '16px',
} as const

export const shadows = {
  subtle: '0 1px 2px rgba(0, 0, 0, 0.04)',
  elevated: '0 4px 12px rgba(0, 0, 0, 0.08)',
} as const

export const tokens = { colors, fonts, spacing, radius, shadows } as const
export default tokens
