import type { HTMLAttributes } from 'react'

interface CardProps extends HTMLAttributes<HTMLDivElement> {}

export function Card({ className = '', children, ...props }: CardProps) {
  return (
    <div
      className={`bg-surface border border-hair rounded-md p-6 ${className}`}
      {...props}
    >
      {children}
    </div>
  )
}
