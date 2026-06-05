'use client'
import { HealthPill } from './HealthPill'
import { PressSparkline } from './PressSparkline'
import { useStore } from '@/store/useStore'
import type { Machine } from '@/lib/types'

const EMPTY_SPARKS: never[] = []

interface DataRowProps {
  label: string
  value: number | null
  unit: string
  warn?: boolean
}

function DataRow({ label, value, unit, warn }: DataRowProps) {
  return (
    <div className="flex items-baseline justify-between border-b border-hair py-3 last:border-0">
      <span className="label">{label}</span>
      <span className={`data text-[15px] ${warn ? 'text-warn' : 'text-primary'}`}>
        {value !== null ? value.toFixed(1) : '—'}
        <span className="ml-1.5 text-[10px] text-mute">{unit}</span>
      </span>
    </div>
  )
}

export function MachineCard({ machine }: { machine: Machine }) {
  const sparks = useStore((s) => s.sparks[machine.id] ?? EMPTY_SPARKS)

  const pressureWarn = machine.last_hydraulic_pressure_bar !== null
    && machine.last_hydraulic_pressure_bar > machine.safe_hydraulic_max * 0.95

  const cycleWarn = machine.last_cycle_time_sec !== null
    && machine.last_cycle_time_sec > machine.baseline_cycle_sec * 1.12

  const lineColor = machine.health === 'red' ? 'var(--crit)'
                  : machine.health === 'yellow' ? 'var(--warn)'
                  : 'var(--text-mute)'

  return (
    <div
      className="border bg-surface rounded-md flex flex-col"
      style={{
        borderColor: machine.health === 'red' ? 'color-mix(in srgb, var(--crit) 35%, transparent)'
                   : machine.health === 'yellow' ? 'color-mix(in srgb, var(--warn) 30%, transparent)'
                   : 'var(--hairline)'
      }}
    >
      {/* Header bar */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-hair">
        <div className="flex flex-col min-w-0">
          <div className="flex items-baseline gap-2">
            <span className="text-primary text-[14px] font-medium">{machine.name}</span>
            <span className="data text-[10px] text-mute">{machine.id}</span>
          </div>
          <span className="label text-[9px] mt-0.5 truncate">
            {machine.make.toUpperCase()} · {machine.model_name} · {machine.serial_number}
          </span>
        </div>
        <HealthPill health={machine.health} />
      </div>

      {/* Data rows */}
      <div className="px-5 pt-1 pb-2">
        <DataRow
          label="Hydraulic"
          value={machine.last_hydraulic_pressure_bar}
          unit="bar"
          warn={pressureWarn}
        />
        <DataRow
          label="Cycle"
          value={machine.last_cycle_time_sec}
          unit="sec"
          warn={cycleWarn}
        />
        <DataRow
          label="Mold T"
          value={machine.last_mold_temp_celsius}
          unit="°C"
        />
      </div>

      {/* Sparkline */}
      <div className="border-t border-hair px-5 py-4">
        <div className="flex items-center justify-between mb-2">
          <span className="label">Hydraulic / 60 cycles</span>
          <span className="text-[10px] text-mute data">
            MAX {machine.safe_hydraulic_max.toFixed(0)}
          </span>
        </div>
        <PressSparkline data={sparks} field="pressure" color={lineColor} />
      </div>

      {/* Footer */}
      {machine.last_updated && (
        <div className="border-t border-hair px-5 py-2.5 flex items-center justify-between">
          <span className="label">Updated</span>
          <span className="data text-[10px] text-mute">
            {new Date(machine.last_updated).toLocaleTimeString('en-GB', { hour12: false })}
          </span>
        </div>
      )}
    </div>
  )
}
