'use client'
import { LineChart, Line, ResponsiveContainer, Tooltip, YAxis } from 'recharts'

interface SparkPoint {
  t: number
  pressure: number
  cycle: number
  mold: number
}

export function PressSparkline({ data, field, color }: {
  data: SparkPoint[]
  field: keyof SparkPoint
  color: string
}) {
  if (data.length < 2) {
    return (
      <div className="h-12 flex items-center justify-center">
        <span className="label">awaiting data</span>
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={48}>
      <LineChart data={data} margin={{ top: 2, right: 0, bottom: 2, left: 0 }}>
        <YAxis domain={['auto', 'auto']} hide />
        <Tooltip
          contentStyle={{
            background: 'var(--surface)',
            border: '1px solid var(--hairline)',
            borderRadius: 4,
            fontSize: 10,
            fontFamily: "'JetBrains Mono', ui-monospace, monospace",
            padding: '4px 8px',
            color: 'var(--text)',
          }}
          labelFormatter={() => ''}
          formatter={(v) => [typeof v === 'number' ? v.toFixed(1) : v, '']}
          cursor={{ stroke: 'var(--hairline-strong)', strokeWidth: 1 }}
        />
        <Line
          type="monotone"
          dataKey={field as string}
          stroke={color}
          strokeWidth={1}
          dot={false}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
