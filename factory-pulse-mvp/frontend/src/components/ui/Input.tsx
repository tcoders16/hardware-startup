import type { InputHTMLAttributes } from 'react'

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {}

export function Input({ className = '', ...props }: InputProps) {
  return (
    <input
      className={`w-full bg-surface border border-hair rounded-sm px-4 py-3 text-base text-primary placeholder:text-mute focus:outline-none focus:border-hair-strong transition-colors ${className}`}
      {...props}
    />
  )
}
