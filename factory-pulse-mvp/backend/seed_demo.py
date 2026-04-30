"""Seed the SQLite DB with realistic injection molding history.

Generates ~500 cycles per press (last 30 minutes of production), with P1
showing a slow hydraulic pressure drift that triggers the rules engine.

Run from the backend/ directory:
    python seed_demo.py
"""
from __future__ import annotations

import json
import math
import random
import sys
from datetime import datetime, timedelta, timezone

# Make sure app/ is importable
sys.path.insert(0, ".")

from sqlmodel import Session

from app.db import get_engine, init_db
from app.ml.rule_profiles import RULE_PROFILES, get_profile
from app.ml.rules import check_rules
from app.models import Anomaly, Machine, Reading


SEED = 42
random.seed(SEED)

NOW = datetime.utcnow()

# ------------------------------------------------------------------
# Press configurations
# ------------------------------------------------------------------
PRESSES = [
    {
        "id": "M1",
        "base_hydraulic": 142.0,
        "base_cycle": 32.0,
        "base_mold": 65.0,
        "base_barrel": 215.0,
        "base_shot": 38.5,
        # P1: hydraulic pressure drifting up over the last 100 cycles (pump degradation)
        "anomaly": "pressure_drift",
    },
    {
        "id": "M2",
        "base_hydraulic": 136.0,
        "base_cycle": 28.0,
        "base_mold": 62.0,
        "base_barrel": 210.0,
        "base_shot": 22.0,
        "anomaly": None,  # healthy
    },
    {
        "id": "M3",
        "base_hydraulic": 148.0,
        "base_cycle": 40.0,
        "base_mold": 68.0,
        "base_barrel": 220.0,
        "base_shot": 55.0,
        # P3: mold temp slightly drifted out of band
        "anomaly": "mold_temp_low",
    },
]

CYCLES_PER_PRESS = 500   # ~30 min of production at 1 cycle per ~3.6s


def gauss(mu: float, sigma: float) -> float:
    return random.gauss(mu, sigma)


def make_reading(press: dict, cycle_idx: int, timestamp: datetime) -> Reading:
    """Generate one realistic injection molding reading."""
    total = CYCLES_PER_PRESS
    frac = cycle_idx / total                    # 0 → 1 as cycles progress
    drift = math.sin(cycle_idx / 30.0) * 1.5   # slow sinusoidal baseline drift

    # ---- hydraulic pressure ----
    pressure = press["base_hydraulic"] + drift + gauss(0, 0.5)
    if press["anomaly"] == "pressure_drift":
        # Drift upward over the last 40% of cycles — crosses safe limit (~160 bar)
        if frac > 0.55:
            ramp = (frac - 0.55) / 0.45        # 0 → 1
            pressure += ramp * 24.0            # up to +24 bar drift (peaks ~166 bar)

    # ---- cycle time ----
    cycle_time = press["base_cycle"] + gauss(0, 0.3)

    # ---- mold temperature ----
    mold_temp = press["base_mold"] + gauss(0, 0.4)
    if press["anomaly"] == "mold_temp_low":
        # Temp slowly drops below min (58°C) in last 30% of cycles
        if frac > 0.70:
            ramp = (frac - 0.70) / 0.30
            mold_temp -= ramp * 9.0

    b1 = press["base_barrel"] + gauss(0, 0.6)

    return Reading(
        machine_id=press["id"],
        cycle_number=cycle_idx + 1,
        cycle_time_sec=round(max(10.0, cycle_time), 2),
        injection_time_sec=round(max(0.5, cycle_time * 0.13 + gauss(0, 0.05)), 2),
        hold_pressure_bar=round(max(0.0, pressure * 0.94 + gauss(0, 0.3)), 2),
        hold_time_sec=round(max(0.3, cycle_time * 0.10 + gauss(0, 0.03)), 2),
        cooling_time_sec=round(max(5.0, cycle_time * 0.58 + gauss(0, 0.2)), 2),
        mold_temp_celsius=round(mold_temp, 1),
        barrel_temp_zone1_celsius=round(b1, 1),
        barrel_temp_zone2_celsius=round(b1 + 5.0 + gauss(0, 0.4), 1),
        barrel_temp_zone3_celsius=round(b1 + 10.0 + gauss(0, 0.4), 1),
        shot_weight_grams=round(max(1.0, press["base_shot"] + gauss(0, 0.15)), 2),
        screw_position_mm=round(12.0 + gauss(0, 0.3), 1),
        screw_speed_rpm=round(175 + gauss(0, 3)),
        hydraulic_pressure_bar=round(max(0.0, pressure), 1),
        motor_current_amps=round(max(0.0, 12.0 + (pressure - press["base_hydraulic"]) * 0.08 + gauss(0, 0.2)), 2),
        machine_state="running",
        alarm_codes="[]",
        timestamp=timestamp,
    )


def main() -> None:
    print("Initialising DB …")
    init_db()
    engine = get_engine()

    with Session(engine) as s:
        # Cycle interval: spread 500 cycles over 30 minutes
        interval_sec = (30 * 60) / CYCLES_PER_PRESS   # ≈ 3.6 s per cycle

        for press in PRESSES:
            machine = s.get(Machine, press["id"])
            if machine is None:
                print(f"  WARNING: machine {press['id']} not in DB — run init_db first")
                continue

            print(f"  Seeding {CYCLES_PER_PRESS} cycles for {press['id']} ({press['anomaly'] or 'healthy'}) …")
            readings: list[Reading] = []
            for i in range(CYCLES_PER_PRESS):
                ts = NOW - timedelta(seconds=(CYCLES_PER_PRESS - i) * interval_sec)
                r = make_reading(press, i, ts)
                s.add(r)
                readings.append(r)

            s.flush()   # assign IDs

            # Run rules engine to generate anomalies
            anomaly_count = 0
            recent: list[Reading] = []
            last_anomaly_rule: dict[str, datetime] = {}

            for i, r in enumerate(readings):
                frac = i / CYCLES_PER_PRESS
                violations = check_rules(machine, r, recent)
                recent.append(r)
                if len(recent) > 50:
                    recent.pop(0)

                # Mark reading as anomalous if it's in the drifted zone (even if
                # the alert itself is suppressed by deduplication)
                is_in_anomaly_zone = False
                if press["anomaly"] == "pressure_drift" and frac > 0.55:
                    is_in_anomaly_zone = True
                if press["anomaly"] == "mold_temp_low" and frac > 0.70:
                    is_in_anomaly_zone = True
                if is_in_anomaly_zone:
                    r.is_anomaly = True

                for v in violations:
                    rule = v.get("rule_triggered", "")
                    last_fired = last_anomaly_rule.get(rule)
                    # Suppress alert record if same rule fired within 30 min
                    if last_fired and (r.timestamp - last_fired).total_seconds() < 1800:
                        continue
                    profile = get_profile(rule)
                    a = Anomaly(
                        machine_id=r.machine_id,
                        reading_id=r.id,
                        severity=v["severity"],
                        reason=v["reason"],
                        rule_triggered=rule,
                        failure_mode=profile["failure_mode"] if profile else None,
                        time_to_failure_hours=profile["time_to_failure_hours"] if profile else None,
                        recommended_action=profile["actions"]["english"] if profile else None,
                        estimated_savings_inr=profile["estimated_savings_inr"] if profile else 0,
                        timestamp=r.timestamp,
                    )
                    s.add(a)
                    last_anomaly_rule[rule] = r.timestamp
                    anomaly_count += 1

            s.commit()
            print(f"    → {CYCLES_PER_PRESS} readings, {anomaly_count} anomalies")

        # ----------------------------------------------------------
        # Backfill historical "wins" — one or two catches per day for
        # the last 7 days, so the weekly savings view is impressive.
        # ----------------------------------------------------------
        backfill = [
            (1, "M2", "hydraulic_pressure_max",   "high",   "Hydraulic pressure 154 bar exceeded safe limit 150 bar"),
            (2, "M3", "mold_temp_out_of_band",    "medium", "Mold temperature 56°C is low — heater band issue"),
            (2, "M1", "cycle_time_drift",         "medium", "Cycle time drifted 17% above baseline — cooling blockage"),
            (3, "M2", "hydraulic_pressure_trend", "medium", "Hydraulic pressure trending up — pump weakening"),
            (4, "M1", "alarm_codes",              "critical", "PLC alarm: AL-23 hydraulic over-temp"),
            (5, "M3", "unexpected_stop",          "high",   "Press stopped unexpectedly mid-cycle"),
            (6, "M2", "mold_temp_out_of_band",    "medium", "Mold temperature 51°C — coolant flow restricted"),
            (7, "M1", "hydraulic_pressure_trend", "medium", "Hydraulic pressure climbing — bearing wear"),
        ]
        print("\n  Backfilling 7 days of historical wins …")
        for days_ago, mid, rule, sev, reason in backfill:
            ts = NOW - timedelta(days=days_ago, hours=random.randint(2, 18))
            profile = get_profile(rule)
            a = Anomaly(
                machine_id=mid,
                reading_id=None,
                severity=sev,
                reason=reason,
                rule_triggered=rule,
                failure_mode=profile["failure_mode"] if profile else None,
                time_to_failure_hours=profile["time_to_failure_hours"] if profile else None,
                recommended_action=profile["actions"]["english"] if profile else None,
                estimated_savings_inr=profile["estimated_savings_inr"] if profile else 0,
                timestamp=ts,
            )
            s.add(a)
        s.commit()

        total_saved = sum(
            (get_profile(rule)["estimated_savings_inr"] if get_profile(rule) else 0)
            for _, _, rule, _, _ in backfill
        )
        print(f"    → 8 historical alerts, ₹{total_saved:,} backfilled savings")

    print("\nDemo seed complete. Restart the backend and open http://localhost:3000")


if __name__ == "__main__":
    main()
