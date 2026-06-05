export interface Machine {
  id: string                // M1, M2, M3...
  device_id: string         // dev-xxxxxxxxxxxx (IoT identifier)
  serial_number: string     // HM1200-2023-00001
  name: string              // "Machine 1"
  make: string
  model_name: string
  year: number
  safe_hydraulic_max: number
  baseline_cycle_sec: number
  current_status: string
  health: 'green' | 'yellow' | 'red' | 'unknown'
  last_hydraulic_pressure_bar: number | null
  last_cycle_time_sec: number | null
  last_mold_temp_celsius: number | null
  last_updated: string | null
}

export interface Reading {
  id: number
  machine_id: string
  cycle_number: number
  cycle_time_sec: number
  hydraulic_pressure_bar: number
  mold_temp_celsius: number
  shot_weight_grams: number
  barrel_temp_zone1_celsius: number
  motor_current_amps: number
  machine_state: string
  is_anomaly: boolean
  timestamp: string
}

export interface Anomaly {
  id: number
  machine_id: string
  reading_id: number | null
  severity: 'low' | 'medium' | 'high' | 'critical'
  reason: string
  rule_triggered: string | null
  failure_mode?: string | null
  time_to_failure_hours?: number | null
  recommended_action?: string | null
  estimated_savings_inr?: number
  timestamp: string
}

export interface SavingsBreakdownItem {
  rule_triggered: string | null
  failure_mode: string | null
  machine_id: string
  count: number
  total_inr: number
}

export interface WeeklySavings {
  total_inr: number
  alert_count: number
  period_start: string
  period_end: string
  breakdown: SavingsBreakdownItem[]
  top_savings: Anomaly[]
}

// Sprint 1 — ML pump-risk snapshot pushed on every WS reading once the
// detector has enough warmup data (~40s of telemetry).
export interface PumpRisk {
  baseline_bar: number
  current_avg_bar: number
  slope_bar_per_min: number
  drift_pct: number
  duration_above_baseline: number
  risk_score: number          // 0..1
  severity: 'nominal' | 'low' | 'medium' | 'high' | 'critical'
  samples_used: number
}

export interface LiveEvent {
  type: 'reading'
  machine_id: string
  cycle_number: number
  hydraulic_pressure_bar: number
  cycle_time_sec: number
  mold_temp_celsius: number
  shot_weight_grams: number
  motor_current_amps: number
  machine_state: string
  is_anomaly: boolean
  timestamp: string
  anomalies?: Partial<Anomaly>[]
  pump_risk?: PumpRisk
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}
