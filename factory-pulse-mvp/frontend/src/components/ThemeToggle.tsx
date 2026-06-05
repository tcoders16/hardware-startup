'use client'
import { useEffect, useState } from 'react'

type Theme = 'dark' | 'light'

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>('light')

  useEffect(() => {
    const saved = (typeof window !== 'undefined' ? localStorage.getItem('theme') : null) as Theme | null
    const systemPref: Theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
    const initial: Theme = saved ?? systemPref
    applyTheme(initial)
    setTheme(initial)
  }, [])

  function applyTheme(t: Theme) {
    document.documentElement.classList.remove('light', 'dark')
    document.documentElement.classList.add(t)
    localStorage.setItem('theme', t)
  }

  function toggle() {
    const next: Theme = theme === 'dark' ? 'light' : 'dark'
    setTheme(next)
    applyTheme(next)
  }

  return (
    <button
      onClick={toggle}
      className="font-mono text-[10px] tracking-[0.18em] font-medium uppercase text-white/40 hover:text-white transition-colors"
      aria-label="Toggle theme"
    >
      {theme === 'dark' ? 'LIGHT' : 'DARK'}
    </button>
  )
}
