'use client'
import { useEffect } from 'react'

export type ViewMode = 'owner' | 'ops'

interface Props {
  mode: ViewMode
  onChange: (mode: ViewMode) => void
}

export function ViewToggle({ mode, onChange }: Props) {
  useEffect(() => {
    const saved = localStorage.getItem('viewMode') as ViewMode | null
    if (saved && saved !== mode) onChange(saved)
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function set(next: ViewMode) {
    localStorage.setItem('viewMode', next)
    onChange(next)
  }

  return (
    <div className="inline-flex border border-white/20 rounded-sm overflow-hidden">
      <button
        onClick={() => set('owner')}
        className={`font-mono text-[10px] tracking-[0.18em] font-medium uppercase px-3 py-1.5 transition-colors ${
          mode === 'owner'
            ? 'bg-white/15 text-white'
            : 'text-white/40 hover:text-white/70'
        }`}
      >
        Owner
      </button>
      <button
        onClick={() => set('ops')}
        className={`font-mono text-[10px] tracking-[0.18em] font-medium uppercase px-3 py-1.5 transition-colors ${
          mode === 'ops'
            ? 'bg-white/15 text-white'
            : 'text-white/40 hover:text-white/70'
        }`}
      >
        Ops
      </button>
    </div>
  )
}

export function readInitialView(): ViewMode {
  if (typeof window === 'undefined') return 'owner'
  return (localStorage.getItem('viewMode') as ViewMode | null) ?? 'owner'
}
