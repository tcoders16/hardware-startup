"""Rule-based anomaly detection for injection molding presses.

Each rule returns a dict with {severity, reason, rule_triggered} if triggered,
or None if the reading is within safe bounds.

Severity levels: low | medium | high | critical
"""
from __future__ import annotations

import logging
from typing import Optional

from app.ml import degradation
from app.models import Machine, Reading

log = logging.getLogger("rules")


def _recent_avg(readings: list[Reading], field: str, n: int) -> Optional[float]:
    sample = readings[-n:] if len(readings) >= n else readings
    if not sample:
        return None
    return sum(getattr(r, field) for r in sample) / len(sample)


def check_rules(
    machine: Machine,
    reading: Reading,
    recent: list[Reading],  # last N readings for this machine, newest LAST
) -> tuple[list[dict], Optional[dict]]:
    """Run heuristic rules + ML scorer.

    Returns (alerts, pump_risk_dict_or_None). The pump_risk dict is the latest
    scorer output for `machine.id` — None until we have enough warmup data.
    The ingestor surfaces it on the live WS event so the dashboard can render
    the gauge whether or not a rule fired.
    """
    alerts: list[dict] = []

    # ML layer — runs every reading, doesn't fire unless risk is meaningful.
    pump_risk = degradation.score(machine.id, recent)
    if pump_risk is not None and pump_risk["severity"] in ("high", "critical"):
        alerts.append({
            "severity": pump_risk["severity"],
            "reason": (
                f"Pump risk score {pump_risk['risk_score']:.2f} — "
                f"baseline {pump_risk['baseline_bar']:.0f} bar, "
                f"now {pump_risk['current_avg_bar']:.0f} bar "
                f"({pump_risk['drift_pct']:+.1f}%), "
                f"slope {pump_risk['slope_bar_per_min']:+.2f} bar/min. "
                "Replace seal kit before failure."
            ),
            "rule_triggered": "hydraulic_pump_risk",
        })

    # Rule 1 — hydraulic pressure above safe limit
    if reading.hydraulic_pressure_bar > machine.safe_hydraulic_max:
        alerts.append({
            "severity": "high",
            "reason": (
                f"Hydraulic pressure {reading.hydraulic_pressure_bar:.0f} bar "
                f"exceeded safe limit {machine.safe_hydraulic_max:.0f} bar"
            ),
            "rule_triggered": "hydraulic_pressure_max",
        })

    # Rule 2 — hydraulic pressure trending up (PUMP DEGRADATION — Sprint 1 target)
    # Compare the OLDEST 10 readings in the buffer (true baseline from ~6 min ago)
    # to the NEWEST 10 readings (now). With a 200-reading buffer, the oldest entries
    # predate any short-term drift, so the baseline doesn't get polluted by the trend.
    # ₹3,00,000+ saved per catch — see app/ml/rule_profiles.py
    if len(recent) >= 50:
        baseline_window = recent[:10]          # oldest 10 readings in the buffer
        current_window = recent[-10:]          # newest 10 readings (last ~20 sec)
        avg_base = sum(r.hydraulic_pressure_bar for r in baseline_window) / len(baseline_window)
        avg_curr = sum(r.hydraulic_pressure_bar for r in current_window) / len(current_window)
        if avg_base > 0 and avg_curr > avg_base * 1.04:    # 4% climb = early warning
            alerts.append({
                "severity": "high",
                "reason": (
                    f"Hydraulic pressure trending up — "
                    f"current {avg_curr:.0f} bar vs baseline {avg_base:.0f} bar "
                    f"({((avg_curr/avg_base)-1)*100:.1f}% increase over ~6 min). "
                    "Pump seal/bushing degradation likely. Replace seal kit before failure."
                ),
                "rule_triggered": "hydraulic_pressure_trend",
            })

    # Rule 3 — cycle time sustained drift (10+ cycles)
    if len(recent) >= 10:
        avg_cycle = _recent_avg(recent, "cycle_time_sec", 10)
        if avg_cycle and avg_cycle > machine.baseline_cycle_sec * 1.15:
            alerts.append({
                "severity": "medium",
                "reason": (
                    f"Cycle time {avg_cycle:.1f}s is 15%+ above baseline "
                    f"{machine.baseline_cycle_sec:.1f}s — possible cooling or mold issue"
                ),
                "rule_triggered": "cycle_time_drift",
            })

    # Rule 4 — mold temperature out of band
    if (
        reading.mold_temp_celsius < machine.mold_temp_min
        or reading.mold_temp_celsius > machine.mold_temp_max
    ):
        direction = "low" if reading.mold_temp_celsius < machine.mold_temp_min else "high"
        alerts.append({
            "severity": "medium",
            "reason": (
                f"Mold temperature {reading.mold_temp_celsius:.1f}°C is {direction} — "
                f"safe band [{machine.mold_temp_min:.0f}–{machine.mold_temp_max:.0f}°C]. "
                "Check temperature controller."
            ),
            "rule_triggered": "mold_temp_out_of_band",
        })

    # Rule 5 — machine unexpectedly stopped
    if reading.machine_state == "stopped":
        alerts.append({
            "severity": "high",
            "reason": "Machine unexpectedly stopped — check for jam, E-stop, or power fault",
            "rule_triggered": "unexpected_stop",
        })

    # Rule 6 — active alarm codes
    import json
    codes = []
    try:
        codes = json.loads(reading.alarm_codes or "[]")
    except Exception:
        pass
    if codes:
        alerts.append({
            "severity": "critical",
            "reason": f"Active alarm codes: {', '.join(codes)}",
            "rule_triggered": "alarm_codes",
        })

    return alerts, pump_risk
