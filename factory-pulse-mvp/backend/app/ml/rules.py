"""Rule-based anomaly detection for injection molding presses.

Each rule returns a dict with {severity, reason, rule_triggered} if triggered,
or None if the reading is within safe bounds.

Severity levels: low | medium | high | critical
"""
from __future__ import annotations

import logging
from typing import Optional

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
) -> list[dict]:
    """Return list of rule violations; empty list = all clear."""
    alerts: list[dict] = []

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

    # Rule 2 — hydraulic pressure trending up (compare last 30 vs last 5 readings)
    if len(recent) >= 30:
        avg_30 = _recent_avg(recent, "hydraulic_pressure_bar", 30)
        avg_5 = _recent_avg(recent[-5:], "hydraulic_pressure_bar", 5)
        if avg_30 and avg_5 and avg_5 > avg_30 * 1.06:
            alerts.append({
                "severity": "medium",
                "reason": (
                    f"Hydraulic pressure trending up — "
                    f"recent avg {avg_5:.0f} bar vs baseline {avg_30:.0f} bar. "
                    "Possible pump degradation."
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

    return alerts
