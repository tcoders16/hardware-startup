'use client'
/**
 * OpsView — the full mission-control dashboard for the daily operator persona.
 * High data density, real-time updates, drill-down friendly.
 */
import { useEffect } from 'react'
import { AlertsPanel } from '@/components/AlertsPanel'
import { ChatPanel } from '@/components/ChatPanel'
import { MachineCard } from '@/components/MachineCard'
import { PumpHealthCard } from '@/components/PumpHealthCard'
import { SavingsHero } from '@/components/SavingsHero'
import { fetchAnomalies, fetchMachines, fetchTelemetry } from '@/lib/api'
import { useStore } from '@/store/useStore'
import { useWebSocket } from '@/hooks/useWebSocket'
import type { Anomaly, Machine } from '@/lib/types'

const PUMP_RULES = new Set([
  'hydraulic_pump_risk',
  'hydraulic_pressure_trend',
  'hydraulic_pressure_max',
])

export function OpsView() {
  const machines       = useStore((s) => s.machines)
  const setMachines    = useStore((s) => s.setMachines)
  const setAnomalies   = useStore((s) => s.setAnomalies)
  const applyLiveEvent = useStore((s) => s.applyLiveEvent)
  const pumpRiskMap    = useStore((s) => s.pumpRisk)
  const anomalies      = useStore((s) => s.anomalies)

  // Latest pump-related anomaly per machine, by timestamp desc.
  const latestPumpAnomalyByMachine = anomalies.reduce<Record<string, Anomaly>>((acc, a) => {
    if (!a.rule_triggered || !PUMP_RULES.has(a.rule_triggered)) return acc
    const cur = acc[a.machine_id]
    if (!cur || new Date(a.timestamp) > new Date(cur.timestamp)) {
      acc[a.machine_id] = a
    }
    return acc
  }, {})

  useEffect(() => {
    fetchMachines().then(setMachines).catch(console.error)
    fetchAnomalies().then(setAnomalies).catch(console.error)
  }, [setMachines, setAnomalies])

  useEffect(() => {
    machines.forEach((m: Machine) => {
      fetchTelemetry(m.id, 60).then((readings) => {
        readings.forEach((r) =>
          applyLiveEvent({
            type: 'reading',
            machine_id: r.machine_id,
            cycle_number: r.cycle_number,
            hydraulic_pressure_bar: r.hydraulic_pressure_bar,
            cycle_time_sec: r.cycle_time_sec,
            mold_temp_celsius: r.mold_temp_celsius,
            shot_weight_grams: r.shot_weight_grams,
            motor_current_amps: r.motor_current_amps,
            machine_state: r.machine_state,
            is_anomaly: r.is_anomaly,
            timestamp: r.timestamp,
          })
        )
      }).catch(console.error)
    })
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [machines.length])

  useWebSocket()

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[1fr_400px]">

      {/* Left column */}
      <div className="flex flex-col gap-5 p-6 overflow-y-auto border-r border-hair">

        <SavingsHero />

        <section>
          <div className="flex items-center justify-between mb-3 px-1">
            <span className="label">Sprint 1 · Hydraulic pump degradation</span>
            <span className="data text-[10px] text-mute">EWMA baseline + slope · ML risk</span>
          </div>
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
            {machines.length === 0 ? (
              <div className="col-span-full border border-hair bg-surface rounded-md py-12 flex items-center justify-center">
                <span className="label">waiting for telemetry · warming up detector</span>
              </div>
            ) : (
              machines.map((m: Machine) => (
                <PumpHealthCard
                  key={`pump-${m.id}`}
                  machine={m}
                  pumpRisk={pumpRiskMap[m.id]}
                  latestPumpAnomaly={latestPumpAnomalyByMachine[m.id]}
                />
              ))
            )}
          </div>
        </section>

        <section>
          <div className="flex items-center justify-between mb-3 px-1">
            <span className="label">Production units</span>
            <span className="data text-[10px] text-mute">Real-time · 2s tick</span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {machines.length === 0 ? (
              <div className="col-span-full border border-hair bg-surface rounded-md py-16 flex items-center justify-center">
                <span className="label">connecting to telemetry stream</span>
              </div>
            ) : (
              machines.map((m: Machine) => <MachineCard key={m.id} machine={m} />)
            )}
          </div>
        </section>

        <section className="flex-1 min-h-[400px]">
          <AlertsPanel />
        </section>
      </div>

      {/* Right column — chat */}
      <div className="p-6 flex flex-col">
        <ChatPanel />
      </div>

    </div>
  )
}
