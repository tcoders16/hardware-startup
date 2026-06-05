"""Convert UCI Hydraulic Systems dataset → Kavach-compatible CSV.

Source: https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems
License: CC BY 4.0

The dataset has 2205 cycles of a hydraulic test rig with 6 pressure sensors,
4 temperature sensors, motor power, flow, vibration — and labeled pump leak
severity (0=none, 1=weak, 2=severe).

This script:
  1. Loads the raw tab-delimited sensor matrices
  2. Averages each 60s cycle into a single row
  3. Maps sensor fields to Kavach telemetry schema
  4. Outputs two CSVs:
     - hydraulic_all.csv   → all 2205 cycles, original order
     - hydraulic_degrade.csv → 800 cycles sorted: 400 healthy → 200 weak → 200 severe
       (simulates a machine degrading over time — for model testing)

Usage:
    cd backend
    python -m data.convert_hydraulic
"""
from __future__ import annotations

import logging
import numpy as np
import pandas as pd
from pathlib import Path

log = logging.getLogger("convert_hydraulic")

RAW_DIR = Path("data/hydraulic_raw")
OUT_DIR = Path("data")


def load_sensor(name: str) -> np.ndarray:
    """Load a tab-delimited sensor matrix. Rows=cycles, cols=samples."""
    return np.loadtxt(RAW_DIR / f"{name}.txt")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    log.info("Loading raw sensor data from %s", RAW_DIR)

    # Load sensors — average across time axis (axis=1) to get one value per cycle
    ps1 = load_sensor("PS1").mean(axis=1)  # main hydraulic pressure (bar)
    ps2 = load_sensor("PS2").mean(axis=1)  # secondary pressure (bar)
    ts1 = load_sensor("TS1").mean(axis=1)  # temperature sensor 1 (°C)
    ts2 = load_sensor("TS2").mean(axis=1)  # temperature sensor 2 (°C)
    ts3 = load_sensor("TS3").mean(axis=1)  # temperature sensor 3 (°C)
    ts4 = load_sensor("TS4").mean(axis=1)  # temperature sensor 4 (°C)
    eps1 = load_sensor("EPS1").mean(axis=1)  # motor power (W)
    fs1 = load_sensor("FS1").mean(axis=1)   # volume flow (l/min)
    vs1 = load_sensor("VS1").mean(axis=1)   # vibration (mm/s)

    # Also grab per-cycle std dev of pressure (noise / instability indicator)
    ps1_raw = load_sensor("PS1")
    ps1_std = ps1_raw.std(axis=1)

    # Target labels
    profile = np.loadtxt(RAW_DIR / "profile.txt")
    pump_leak = profile[:, 2].astype(int)      # 0=none, 1=weak, 2=severe
    cooler = profile[:, 0].astype(int)
    valve = profile[:, 1].astype(int)
    accum = profile[:, 3].astype(int)
    stable = profile[:, 4].astype(int)

    n = len(ps1)
    log.info("Building %d-row dataframe", n)

    df = pd.DataFrame({
        "cycle_number": np.arange(1, n + 1),
        "hydraulic_pressure_bar": np.round(ps1, 2),
        "hold_pressure_bar": np.round(ps2, 2),
        "mold_temp_celsius": np.round(ts4, 2),
        "barrel_temp_zone1_celsius": np.round(ts1, 2),
        "barrel_temp_zone2_celsius": np.round(ts2, 2),
        "barrel_temp_zone3_celsius": np.round(ts3, 2),
        "motor_current_amps": np.round(eps1 / 240.0, 2),  # P = V*I → I = P/240
        "flow_lpm": np.round(fs1, 2),
        "vibration_mms": np.round(vs1, 2),
        "pressure_std": np.round(ps1_std, 3),
        # Derived fields matching Kavach schema
        "cycle_time_sec": np.round(60.0 / (fs1 / 2.0 + 0.5) * 0.55, 2),
        "injection_time_sec": np.round(60.0 / (fs1 / 2.0 + 0.5) * 0.55 * 0.13, 2),
        "hold_time_sec": np.round(60.0 / (fs1 / 2.0 + 0.5) * 0.55 * 0.10, 2),
        "cooling_time_sec": np.round(60.0 / (fs1 / 2.0 + 0.5) * 0.55 * 0.58, 2),
        "shot_weight_grams": np.round(38.0 + (ps1 - 155.0) * 0.15, 2),
        "screw_position_mm": 12.0,
        "screw_speed_rpm": np.round(vs1 * 50, 0),  # proxy from vibration
        # Ground truth labels
        "pump_leak": pump_leak,
        "cooler_condition": cooler,
        "valve_condition": valve,
        "accumulator_bar": accum,
        "stable": stable,
    })

    # --- Full dataset ---
    full_path = OUT_DIR / "hydraulic_all.csv"
    df.to_csv(full_path, index=False)
    log.info("Wrote %s (%d rows)", full_path, len(df))

    # --- Degradation scenario ---
    # Pick 400 healthy → 200 weak → 200 severe (only stable cycles)
    stable_mask = df["stable"] == 0
    healthy = df[(df["pump_leak"] == 0) & stable_mask].head(400)
    weak    = df[(df["pump_leak"] == 1) & stable_mask].head(200)
    severe  = df[(df["pump_leak"] == 2) & stable_mask].head(200)

    degrade = pd.concat([healthy, weak, severe], ignore_index=True)
    degrade["cycle_number"] = np.arange(1, len(degrade) + 1)
    degrade_path = OUT_DIR / "hydraulic_degrade.csv"
    degrade.to_csv(degrade_path, index=False)

    log.info("Wrote %s (%d rows: %d healthy → %d weak → %d severe)",
             degrade_path, len(degrade), len(healthy), len(weak), len(severe))

    # Summary stats
    for label, subset in [("healthy", healthy), ("weak", weak), ("severe", severe)]:
        p = subset["hydraulic_pressure_bar"]
        log.info("  %s: pressure mean=%.1f std=%.1f range=[%.1f, %.1f]",
                 label, p.mean(), p.std(), p.min(), p.max())


if __name__ == "__main__":
    main()
