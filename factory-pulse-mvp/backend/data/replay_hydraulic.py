"""Replay UCI Hydraulic Systems data through Kavach MQTT pipeline.

Publishes real hydraulic-rig sensor data as if it were a Haitian press,
so the degradation detector and rules engine process real-world signals.

The default file (hydraulic_degrade.csv) simulates a machine transitioning:
  cycles 1–400:   pump_leak=0  (healthy baseline)
  cycles 401–600: pump_leak=1  (weak leak — early degradation)
  cycles 601–800: pump_leak=2  (severe leak — approaching seizure)

Usage:
    # Stop the simulator first, then:
    python -m data.replay_hydraulic                          # 1× speed (2s/cycle)
    python -m data.replay_hydraulic --speed 5                # 5× faster
    python -m data.replay_hydraulic --machine M2 --speed 10  # as M2, 10× speed
    python -m data.replay_hydraulic --file data/hydraulic_all.csv  # full dataset
"""
from __future__ import annotations

import argparse
import json
import logging
import signal
import sys
import time

import pandas as pd
import paho.mqtt.client as mqtt

sys.path.insert(0, ".")
from app.config import settings

log = logging.getLogger("replay_hydraulic")

LEAK_LABELS = {0: "no_leak", 1: "weak_leak", 2: "severe_leak"}


def build_payload(row: pd.Series, machine_id: str) -> dict:
    """Map a CSV row to a Kavach telemetry payload."""
    return {
        "machine_id": machine_id,
        "machine_make": "haitian",
        "machine_model": "MA1200",
        "cycle_number": int(row["cycle_number"]),
        "cycle_time_sec": float(row["cycle_time_sec"]),
        "injection_time_sec": float(row["injection_time_sec"]),
        "hold_pressure_bar": float(row["hold_pressure_bar"]),
        "hold_time_sec": float(row["hold_time_sec"]),
        "cooling_time_sec": float(row["cooling_time_sec"]),
        "mold_temp_celsius": float(row["mold_temp_celsius"]),
        "barrel_temp_zone1_celsius": float(row["barrel_temp_zone1_celsius"]),
        "barrel_temp_zone2_celsius": float(row["barrel_temp_zone2_celsius"]),
        "barrel_temp_zone3_celsius": float(row["barrel_temp_zone3_celsius"]),
        "shot_weight_grams": float(row["shot_weight_grams"]),
        "screw_position_mm": float(row["screw_position_mm"]),
        "screw_speed_rpm": int(row["screw_speed_rpm"]),
        "hydraulic_pressure_bar": float(row["hydraulic_pressure_bar"]),
        "motor_current_amps": float(row["motor_current_amps"]),
        "machine_state": "running",
        "alarm_codes": [],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay UCI hydraulic data through Kavach")
    parser.add_argument("--machine", default="M2",
                        help="Machine ID to publish as (default: M2)")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="Playback speed multiplier (default: 1.0 = 2s per cycle)")
    parser.add_argument("--file", default="data/hydraulic_degrade.csv",
                        help="CSV file to replay")
    parser.add_argument("--start", type=int, default=0, help="Start from row index")
    parser.add_argument("--end", type=int, default=None, help="Stop at row index")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    df = pd.read_csv(args.file)
    df = df.iloc[args.start:args.end]
    interval = 2.0 / args.speed

    leak_counts = df["pump_leak"].value_counts().sort_index()
    log.info("Replaying %d cycles as %s at %.1fx speed (%.2fs interval)",
             len(df), args.machine, args.speed, interval)
    log.info("Pump leak distribution: %s",
             ", ".join(f"{LEAK_LABELS[k]}={v}" for k, v in leak_counts.items()))

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="hydraulic-replay")
    client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=30)
    client.loop_start()

    stop = {"flag": False}
    signal.signal(signal.SIGINT, lambda *_: stop.update({"flag": True}))

    prev_leak = -1
    for idx, (_, row) in enumerate(df.iterrows()):
        if stop["flag"]:
            break

        payload = build_payload(row, args.machine)
        topic = settings.machine_topic(args.machine)
        client.publish(topic, json.dumps(payload), qos=0)

        leak = int(row["pump_leak"])

        # Log phase transitions
        if leak != prev_leak:
            log.warning("=== PHASE CHANGE at cycle %d: %s ===",
                        idx + 1, LEAK_LABELS[leak].upper())
            prev_leak = leak

        # Periodic status
        if idx % 50 == 0:
            log.info("Cycle %d/%d | pressure=%.1f bar | leak=%s | mold=%.1f°C",
                     idx + 1, len(df),
                     payload["hydraulic_pressure_bar"],
                     LEAK_LABELS[leak],
                     payload["mold_temp_celsius"])

        time.sleep(interval)

    client.loop_stop()
    client.disconnect()
    log.info("Replay complete. %d cycles published.", idx + 1)


if __name__ == "__main__":
    main()
