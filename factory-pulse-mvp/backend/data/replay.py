"""AI4I 2020 → FactoryPulse replay.

Loads the real UCI AI4I dataset and publishes each row through the MQTT
pipeline at a configurable speed — identical to what a real press would send.

Field mapping (AI4I → injection molding proxy):
  Air temperature [K]      → barrel_temp_zone1_celsius  (K - 273.15)
  Process temperature [K]  → mold_temp_celsius           (K - 273.15)
  Rotational speed [rpm]   → screw_speed_rpm
  Torque [Nm]              → hydraulic_pressure_bar      (scaled: 3.8–77 Nm → 120–175 bar)
  Tool wear [min]          → cycle_number
  Derived power (W)        → motor_current_amps          (P / 240V)
  Failure types            → machine_state / alarm_codes

Usage:
    python -m data.replay                        # 1× realtime (2s per reading)
    python -m data.replay --speed 10             # 10× faster
    python -m data.replay --machine P1 --speed 5
    python -m data.replay --start 7000           # start from row 7000 (test split)
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import sys
import time

import pandas as pd
import paho.mqtt.client as mqtt

sys.path.insert(0, ".")
from app.config import settings

log = logging.getLogger("replay")

DATA_PATH = "data/ai4i2020.csv"

# Torque range in dataset: ~3.8 – 76.6 Nm
TORQUE_MIN, TORQUE_MAX = 3.8, 76.6
# Map to hydraulic pressure range for a mid-size press
PRESSURE_MIN, PRESSURE_MAX = 118.0, 175.0

FAILURE_TYPE_LABELS = {
    "TWF": "Tool wear failure — screw/barrel wear detected",
    "HDF": "Heat dissipation failure — barrel zone cooling issue",
    "PWF": "Power failure — motor drive fault",
    "OSF": "Overstrain failure — excessive clamping force",
    "RNF": "Random failure — unclassified fault",
}


def torque_to_pressure(torque: float) -> float:
    """Linear mapping: low torque → normal pressure, high torque → high pressure."""
    t = (torque - TORQUE_MIN) / (TORQUE_MAX - TORQUE_MIN)
    return round(PRESSURE_MIN + t * (PRESSURE_MAX - PRESSURE_MIN), 1)


def power_watts(torque: float, rpm: float) -> float:
    return torque * rpm * 2 * math.pi / 60


def build_payload(row: pd.Series, machine_id: str) -> dict:
    barrel_temp = round(row["Air temperature [K]"] - 273.15, 1)
    mold_temp   = round(row["Process temperature [K]"] - 273.15, 1)
    rpm         = float(row["Rotational speed [rpm]"])
    torque      = float(row["Torque [Nm]"])
    tool_wear   = int(row["Tool wear [min]"])

    pressure   = torque_to_pressure(torque)
    power      = power_watts(torque, rpm)
    current    = round(power / 240.0, 2)     # proxy: P = V × I

    # Cycle time inversely related to speed
    cycle_time = round(60.0 / (rpm / 1000.0 + 0.5) * 0.55, 2)  # heuristic

    # Alarm codes from failure flags
    alarms: list[str] = []
    state = "running"
    if row.get("Machine failure", 0) == 1:
        for ftype in ["TWF", "HDF", "PWF", "OSF", "RNF"]:
            if row.get(ftype, 0) == 1:
                alarms.append(ftype)
        state = "fault"

    return {
        "machine_id": machine_id,
        "machine_make": "haitian",
        "machine_model": "MA1200",
        "cycle_number": tool_wear,
        "cycle_time_sec": cycle_time,
        "injection_time_sec": round(cycle_time * 0.13, 2),
        "hold_pressure_bar": round(pressure * 0.94, 2),
        "hold_time_sec": round(cycle_time * 0.10, 2),
        "cooling_time_sec": round(cycle_time * 0.58, 2),
        "mold_temp_celsius": mold_temp,
        "barrel_temp_zone1_celsius": barrel_temp,
        "barrel_temp_zone2_celsius": round(barrel_temp + 5.0, 1),
        "barrel_temp_zone3_celsius": round(barrel_temp + 10.0, 1),
        "shot_weight_grams": round(38.5 + (torque - 40.0) * 0.1, 2),
        "screw_position_mm": 12.0,
        "screw_speed_rpm": round(rpm * 0.12),  # screw ≈ 12% of main motor speed
        "hydraulic_pressure_bar": pressure,
        "motor_current_amps": current,
        "machine_state": state,
        "alarm_codes": alarms,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--machine", default="P1", help="Machine ID to publish as")
    parser.add_argument("--speed", type=float, default=1.0, help="Playback speed multiplier")
    parser.add_argument("--start", type=int, default=0, help="Start from row index")
    parser.add_argument("--end", type=int, default=None, help="Stop at row index")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    df = pd.read_csv(DATA_PATH)
    df = df.iloc[args.start:args.end]
    interval = 2.0 / args.speed

    log.info("Replaying %d rows as %s at %.1fx speed (%.2fs interval)",
             len(df), args.machine, args.speed, interval)
    log.info("Dataset has %d failures in this slice", df["Machine failure"].sum())

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ai4i-replay")
    client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=30)
    client.loop_start()

    import signal
    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.update({"flag": True}))

    failures_published = 0
    for idx, (_, row) in enumerate(df.iterrows()):
        if stop["flag"]:
            break

        payload = build_payload(row, args.machine)
        topic = settings.machine_topic(args.machine)
        client.publish(topic, json.dumps(payload), qos=0)

        is_failure = row.get("Machine failure", 0) == 1
        if is_failure:
            failures_published += 1
            ftypes = [f for f in ["TWF", "HDF", "PWF", "OSF", "RNF"] if row.get(f, 0) == 1]
            log.warning("ROW %d → FAILURE (%s) pressure=%.1f mold=%.1f°C",
                        args.start + idx, "+".join(ftypes),
                        payload["hydraulic_pressure_bar"], payload["mold_temp_celsius"])
        elif idx % 100 == 0:
            log.info("Row %d | pressure=%.1f bar | mold=%.1f°C | cycle=%.1fs",
                     args.start + idx,
                     payload["hydraulic_pressure_bar"],
                     payload["mold_temp_celsius"],
                     payload["cycle_time_sec"])

        time.sleep(interval)

    client.loop_stop()
    client.disconnect()
    log.info("Replay done. Published %d failure events.", failures_published)


if __name__ == "__main__":
    main()
