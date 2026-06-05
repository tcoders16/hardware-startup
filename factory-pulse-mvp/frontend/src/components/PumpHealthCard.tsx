'use client'
/**
 * PumpHealthCard — Sprint 1 hero.
 *
 * Surfaces every parameter the hydraulic-pump-degradation demo needs:
 *   - live hydraulic_pressure_bar (current cycle)
 *   - EWMA baseline (long-term mean — what "normal" looked like)
 *   - regression slope in bar/min (how fast it's climbing)
 *   - risk_score 0..1 (ML output, gauge)
 *   - drift_pct (how far above baseline)
 *   - time_to_failure_hours + Gujarati recommended_action (from rule_profiles)
 *   - estimated_savings_inr (₹ avoided if the owner acts now)
 *   - 60-cycle sparkline of hydraulic pressure
 *
 * Renders one card per machine. The latest matching anomaly drives the
 * action / savings panel; the latest pump_risk drives the gauge.
 */
import { PressSparkline } from './PressSparkline'
import { useStore } from '@/store/useStore'
import type { Anomaly, Machine, PumpRisk } from '@/lib/types'

const EMPTY_SPARKS: never[] = []

function formatINR(n: number) {
  return n.toLocaleString('en-IN')
}

function severityTone(sev: PumpRisk['severity']): {
  ring: string
  text: string
  pill: string
  label: string
} {
  switch (sev) {
    case 'critical':
      return { ring: 'var(--crit)', text: 'text-crit', pill: 'bg-pill-alert text-crit', label: 'CRITICAL' }
    case 'high':
      return { ring: 'var(--crit)', text: 'text-crit', pill: 'bg-pill-alert text-crit', label: 'HIGH RISK' }
    case 'medium':
      return { ring: 'var(--warn)', text: 'text-warn', pill: 'bg-pill-alert text-warn', label: 'WATCH' }
    case 'low':
      return { ring: 'var(--warn)', text: 'text-warn', pill: 'bg-pill-alert text-warn', label: 'EARLY DRIFT' }
    case 'nominal':
    default:
      return { ring: 'var(--ok)', text: 'text-primary', pill: 'bg-pill-neutral text-primary', label: 'NOMINAL' }
  }
}

/** Half-donut gauge for risk_score (0..1). Pure SVG, no chart library. */
function RiskGauge({ score, ringColor }: { score: number; ringColor: string }) {
  const clamped = Math.max(0, Math.min(1, score))
  // semicircle path, radius 60, stroke 12
  const R = 60
  const C = Math.PI * R
  const offset = C * (1 - clamped)

  return (
    <svg viewBox="0 0 160 90" className="w-full h-auto">
      {/* track */}
      <path
        d="M 20 80 A 60 60 0 0 1 140 80"
        fill="none"
        stroke="var(--hairline)"
        strokeWidth={12}
        strokeLinecap="round"
      />
      {/* fill */}
      <path
        d="M 20 80 A 60 60 0 0 1 140 80"
        fill="none"
        stroke={ringColor}
        strokeWidth={12}
        strokeLinecap="round"
        strokeDasharray={C}
        strokeDashoffset={offset}
      />
      <text
        x="80" y="68"
        textAnchor="middle"
        className="font-mono"
        style={{ fontSize: 26, fill: 'var(--text)', fontWeight: 300 }}
      >
        {(clamped * 100).toFixed(0)}
      </text>
      <text
        x="80" y="84"
        textAnchor="middle"
        style={{ fontSize: 9, fill: 'var(--text-mute)', letterSpacing: '0.15em' }}
      >
        RISK / 100
      </text>
    </svg>
  )
}

interface ParamProps {
  label: string
  value: string
  unit?: string
  warn?: boolean
}

function Param({ label, value, unit, warn }: ParamProps) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="label text-[9px]">{label}</span>
      <span className={`data text-[15px] tabular ${warn ? 'text-warn' : 'text-primary'}`}>
        {value}
        {unit && <span className="ml-1 text-[10px] text-mute">{unit}</span>}
      </span>
    </div>
  )
}

interface PumpHealthCardProps {
  machine: Machine
  pumpRisk?: PumpRisk
  latestPumpAnomaly?: Anomaly
}

export function PumpHealthCard({ machine, pumpRisk, latestPumpAnomaly }: PumpHealthCardProps) {
  const sparks = useStore((s) => s.sparks[machine.id] ?? EMPTY_SPARKS)

  const tone = severityTone(pumpRisk?.severity ?? 'nominal')
  const ttf = latestPumpAnomaly?.time_to_failure_hours
  const savings = latestPumpAnomaly?.estimated_savings_inr ?? 0
  const action = latestPumpAnomaly?.recommended_action

  const slope = pumpRisk?.slope_bar_per_min ?? 0
  const slopeWarn = slope > 0.15
  const drift = pumpRisk?.drift_pct ?? 0
  const driftWarn = drift > 3.0

  return (
    <div
      className="border bg-surface rounded-md overflow-hidden"
      style={{
        borderColor: pumpRisk && pumpRisk.severity !== 'nominal'
          ? `color-mix(in srgb, ${tone.ring} 35%, transparent)`
          : 'var(--hairline)',
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between px-5 py-3 border-b border-hair">
        <div className="flex items-baseline gap-2 min-w-0">
          <span className="text-primary text-[14px] font-medium">{machine.name}</span>
          <span className="data text-[10px] text-mute">{machine.id}</span>
          <span className="label text-[9px] truncate">HYDRAULIC PUMP HEALTH</span>
        </div>
        <span className={`font-mono text-[10px] tracking-[0.18em] px-2 py-0.5 rounded-sm ${tone.pill}`}>
          {tone.label}
        </span>
      </div>

      {/* Gauge + key params */}
      <div className="grid grid-cols-1 sm:grid-cols-[180px_1fr] gap-5 px-5 py-4">
        <div className="flex flex-col items-center justify-center">
          <RiskGauge score={pumpRisk?.risk_score ?? 0} ringColor={tone.ring} />
          <span className="label text-[9px] mt-1">
            {pumpRisk
              ? `${pumpRisk.samples_used} samples · EWMA baseline`
              : 'warming up — need ~20 readings'}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-5 gap-y-4">
          <Param
            label="HYDRAULIC NOW"
            value={machine.last_hydraulic_pressure_bar?.toFixed(1) ?? '—'}
            unit="bar"
            warn={machine.last_hydraulic_pressure_bar != null
              && machine.last_hydraulic_pressure_bar > machine.safe_hydraulic_max * 0.95}
          />
          <Param
            label="BASELINE (EWMA)"
            value={pumpRisk ? pumpRisk.baseline_bar.toFixed(1) : '—'}
            unit="bar"
          />
          <Param
            label="DRIFT vs BASELINE"
            value={pumpRisk ? `${drift >= 0 ? '+' : ''}${drift.toFixed(2)}` : '—'}
            unit="%"
            warn={driftWarn}
          />
          <Param
            label="SLOPE"
            value={pumpRisk ? `${slope >= 0 ? '+' : ''}${slope.toFixed(2)}` : '—'}
            unit="bar/min"
            warn={slopeWarn}
          />
          <Param
            label="ABOVE-BASELINE TIME"
            value={pumpRisk ? `${Math.round(pumpRisk.duration_above_baseline * 100)}` : '—'}
            unit="% of win"
          />
          <Param
            label="SAFE MAX"
            value={machine.safe_hydraulic_max.toFixed(0)}
            unit="bar"
          />
        </div>
      </div>

      {/* Sparkline */}
      <div className="border-t border-hair px-5 py-3">
        <div className="flex items-center justify-between mb-2">
          <span className="label text-[9px]">HYDRAULIC PRESSURE · LAST 60 CYCLES</span>
          <span className="data text-[10px] text-mute">
            {pumpRisk
              ? `now ${pumpRisk.current_avg_bar.toFixed(0)} bar`
              : '—'}
          </span>
        </div>
        <PressSparkline data={sparks} field="pressure" color={tone.ring} />
      </div>

      {/* Action panel — only renders if the rules engine has fired */}
      {latestPumpAnomaly && (
        <div
          className="border-t border-hair px-5 py-4 grid grid-cols-1 sm:grid-cols-[1fr_auto] gap-4 items-start bg-tint-crit"
        >
          <div className="flex flex-col gap-1.5">
            <div className="flex items-baseline gap-3 flex-wrap">
              <span className={`label text-[9px] ${tone.text}`}>RECOMMENDED ACTION</span>
              {ttf != null && (
                <span className="data text-[10px] text-warn">
                  TTF · {ttf === 0 ? 'now' : ttf <= 24 ? `~${ttf}h` : `~${Math.round(ttf / 24)}d`}
                </span>
              )}
              {latestPumpAnomaly.rule_triggered && (
                <span className="data text-[10px] text-mute">
                  {latestPumpAnomaly.rule_triggered}
                </span>
              )}
            </div>
            {action && (
              <p className="text-[14px] leading-relaxed text-primary">
                {action}
              </p>
            )}
          </div>

          {savings > 0 && (
            <div className="flex flex-col items-end shrink-0">
              <span className="label text-[9px]">₹ AT RISK</span>
              <span className="data text-[22px] text-primary tabular font-light">
                ₹{formatINR(savings)}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
