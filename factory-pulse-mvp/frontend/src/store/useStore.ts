'use client'
import { create } from 'zustand'
import type { Anomaly, ChatMessage, LiveEvent, Machine, PumpRisk } from '@/lib/types'

interface SparkPoint {
  t: number
  pressure: number
  cycle: number
  mold: number
}

interface FPStore {
  machines: Machine[]
  sparks: Record<string, SparkPoint[]>     // last 60 readings per machine
  pumpRisk: Record<string, PumpRisk>       // Sprint 1 — latest pump risk per machine
  anomalies: Anomaly[]
  chat: ChatMessage[]
  chatLoading: boolean

  setMachines: (m: Machine[]) => void
  applyLiveEvent: (e: LiveEvent) => void
  setAnomalies: (a: Anomaly[]) => void
  pushChat: (m: ChatMessage) => void
  setChatLoading: (v: boolean) => void
}

export const useStore = create<FPStore>((set) => ({
  machines: [],
  sparks: {},
  pumpRisk: {},
  anomalies: [],
  chat: [],
  chatLoading: false,

  setMachines: (machines) => set({ machines }),

  applyLiveEvent: (e) =>
    set((state) => {
      // Update machine health in-place
      const machines = state.machines.map((m) =>
        m.id !== e.machine_id
          ? m
          : {
              ...m,
              current_status: e.machine_state,
              health: e.is_anomaly ? 'red' : m.health === 'red' ? 'yellow' : m.health,
              last_hydraulic_pressure_bar: e.hydraulic_pressure_bar,
              last_cycle_time_sec: e.cycle_time_sec,
              last_mold_temp_celsius: e.mold_temp_celsius,
              last_updated: e.timestamp,
            } as Machine
      )

      // Add spark point (keep last 60)
      const prev = state.sparks[e.machine_id] ?? []
      const next = [
        ...prev,
        { t: Date.now(), pressure: e.hydraulic_pressure_bar, cycle: e.cycle_time_sec, mold: e.mold_temp_celsius },
      ].slice(-60)

      // Push new anomaly events — preserve full payload from backend
      const newAnomalies: Anomaly[] = (e.anomalies ?? []).map((a, i) => ({
        id: (a as Anomaly).id ?? Date.now() + i,
        machine_id: (a as Anomaly).machine_id ?? e.machine_id,
        reading_id: null,
        severity: a.severity as Anomaly['severity'],
        reason: a.reason ?? '',
        rule_triggered: (a as Anomaly).rule_triggered ?? null,
        failure_mode: (a as Anomaly).failure_mode ?? null,
        time_to_failure_hours: (a as Anomaly).time_to_failure_hours ?? null,
        recommended_action: (a as Anomaly).recommended_action ?? null,
        estimated_savings_inr: (a as Anomaly).estimated_savings_inr ?? 0,
        timestamp: (a as Anomaly).timestamp ?? e.timestamp,
      }))

      const pumpRisk = e.pump_risk
        ? { ...state.pumpRisk, [e.machine_id]: e.pump_risk }
        : state.pumpRisk

      return {
        machines,
        sparks: { ...state.sparks, [e.machine_id]: next },
        pumpRisk,
        anomalies: [...newAnomalies, ...state.anomalies].slice(0, 50),
      }
    }),

  setAnomalies: (anomalies) => set({ anomalies }),
  pushChat: (m) => set((s) => ({ chat: [...s.chat, m] })),
  setChatLoading: (v) => set({ chatLoading: v }),
}))
