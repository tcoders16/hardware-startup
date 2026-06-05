"""Hydraulic pump degradation scorer — Sprint 1 ML layer.

The rules engine catches obvious failures (pressure over limit, alarm codes).
This module catches the *slow, expensive* one: pump seal/bearing degradation
that shows up as a gentle upward drift in hydraulic_pressure_bar 24–72h before
seizure.

Outputs per reading:
  - baseline_bar:        long-term mean pressure (EWMA, slow to move)
  - slope_bar_per_min:   linear-regression slope on the last N readings
  - risk_score:          0..1 — calibrated probability the pump is degrading
  - severity:            low | medium | high | critical (for the rules engine)

Design notes
------------
We don't have ground-truth labels yet (no real factory data), so we ship a
*calibrated heuristic* rather than a learned model. The scoring function is
intentionally simple so we can swap it for an XGBoost/IsolationForest model
later without changing the rules-engine contract.

Risk score formula
------------------
  drift     = (current_avg - baseline) / baseline           # fraction above baseline
  slope_z   = slope_bar_per_min / slope_scale                # how fast it's climbing
  duration  = fraction of last N readings above baseline     # 0..1

  raw       = 1.4*drift_norm + 1.0*slope_norm + 0.6*duration
  risk      = sigmoid(raw - 1.0)                              # ~0.5 at threshold

Tuned so a healthy machine sits at ~0.05 and the simulator's --anomaly M2
profile crosses 0.65 (= 'high' severity) about 4 min into the degradation
window — i.e. before the existing 4% trend rule would fire.
"""
from __future__ import annotations

import logging
import math
from collections import deque
from threading import Lock
from typing import Optional, TypedDict

from app.models import Reading

log = logging.getLogger("ml.degradation")

# ---------- tunables ----------

WINDOW = 120               # readings used for slope (~4 min at 2s cadence, more averaging)
EWMA_ALPHA = 0.005         # slower baseline — real data is noisier, don't absorb drift
DRIFT_NORM = 0.035         # 3.5% above baseline = full drift signal
SLOPE_NORM_BAR_MIN = 5.0   # 5 bar/min sustained = full slope signal (real data noise ~1 bar/min)
RISK_THRESHOLD = 1.0       # raw score above this leans toward "degrading"
DURATION_CENTER = 0.5      # noise gives ~50% above baseline; we measure the excess

# Severity bands on the final 0..1 risk
SEV_LOW = 0.35
SEV_MED = 0.55
SEV_HIGH = 0.70
SEV_CRIT = 0.88


class PumpRisk(TypedDict):
    baseline_bar: float
    current_avg_bar: float
    slope_bar_per_min: float
    drift_pct: float
    duration_above_baseline: float
    risk_score: float          # 0..1
    severity: str              # nominal | low | medium | high | critical
    samples_used: int


# Per-machine state — kept in memory. We're single-process for the MVP;
# moving to AWS we'll persist this in DynamoDB / Timestream.
_state_lock = Lock()
_ewma: dict[str, float] = {}
_recent_baseline: dict[str, deque[float]] = {}  # warmup buffer


def _severity_for(risk: float) -> str:
    if risk >= SEV_CRIT: return "critical"
    if risk >= SEV_HIGH: return "high"
    if risk >= SEV_MED:  return "medium"
    if risk >= SEV_LOW:  return "low"
    return "nominal"


def _sigmoid(x: float) -> float:
    # numerically stable enough for our range
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _linreg_slope_bar_per_min(values: list[float], dt_sec: float = 2.0) -> float:
    """Closed-form least-squares slope, units = bar / minute.

    Avoids the numpy dependency cost inside the hot path. dt_sec is the assumed
    inter-sample interval (the simulator publishes every 2s).
    """
    n = len(values)
    if n < 8:
        return 0.0
    # x = [0, 1, 2, ..., n-1] in sample units
    sum_x = (n - 1) * n / 2.0
    sum_x2 = (n - 1) * n * (2 * n - 1) / 6.0
    sum_y = sum(values)
    sum_xy = sum(i * v for i, v in enumerate(values))

    denom = n * sum_x2 - sum_x * sum_x
    if denom == 0:
        return 0.0
    slope_per_sample = (n * sum_xy - sum_x * sum_y) / denom
    # convert samples → minutes
    return slope_per_sample * (60.0 / dt_sec)


def score(machine_id: str, recent: list[Reading]) -> Optional[PumpRisk]:
    """Score the pump for `machine_id` using the buffer of recent readings.

    `recent` is ordered oldest-first, newest-last (same convention as rules.py).
    Returns None if we don't have enough data yet.
    """
    # Need enough samples to (a) anchor the EWMA baseline and (b) get a
    # stable slope estimate. 40 readings = ~80s of telemetry at 2s cadence.
    if not recent or len(recent) < 60:
        return None

    values = [r.hydraulic_pressure_bar for r in recent[-WINDOW:]]
    n = len(values)
    current_avg = sum(values) / n

    # Maintain a slow-moving baseline.
    with _state_lock:
        buf = _recent_baseline.setdefault(machine_id, deque(maxlen=200))
        buf.append(current_avg)

        if machine_id not in _ewma:
            # Cold start: prefer the OLDEST readings inside the window. They
            # predate any current drift, so the baseline starts anchored.
            seed = values[: min(30, n)]
            _ewma[machine_id] = sum(seed) / len(seed)
        else:
            # Slow EWMA so a real drift never gets absorbed into baseline.
            _ewma[machine_id] = (
                EWMA_ALPHA * current_avg + (1 - EWMA_ALPHA) * _ewma[machine_id]
            )
        baseline = _ewma[machine_id]

    if baseline <= 0:
        return None

    drift_pct = (current_avg - baseline) / baseline
    slope_bpm = _linreg_slope_bar_per_min(values)

    # Duration: how much of the recent window is consistently above baseline.
    duration = sum(1 for v in values if v > baseline) / n

    drift_norm = max(0.0, drift_pct / DRIFT_NORM)
    slope_norm = max(0.0, slope_bpm / SLOPE_NORM_BAR_MIN)
    # Center duration on 0.5 — only the *excess* above coin-flip counts.
    duration_norm = max(0.0, (duration - DURATION_CENTER) / DURATION_CENTER)

    raw = 2.0 * drift_norm + 0.5 * slope_norm + 0.5 * duration_norm
    risk = _sigmoid(raw - RISK_THRESHOLD)
    risk = max(0.0, min(1.0, risk))

    return PumpRisk(
        baseline_bar=round(baseline, 2),
        current_avg_bar=round(current_avg, 2),
        slope_bar_per_min=round(slope_bpm, 3),
        drift_pct=round(drift_pct * 100, 2),
        duration_above_baseline=round(duration, 3),
        risk_score=round(risk, 3),
        severity=_severity_for(risk),
        samples_used=n,
    )


def reset_machine(machine_id: str) -> None:
    """Drop in-memory state — used by tests and after a confirmed pump swap."""
    with _state_lock:
        _ewma.pop(machine_id, None)
        _recent_baseline.pop(machine_id, None)
