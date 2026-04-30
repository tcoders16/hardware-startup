"""Spike storm — visual verification that the pipeline actually fires.

Pumps readings through MQTT to provoke ALL of the rules. Watch the dashboard.

Phases per cycle:
  1. BASELINE  (10s) — 30 normal readings to populate sparklines
  2. SPIKE     (20s) — anomalies on all 3 machines:
        M1 → hydraulic pressure spike  (hydraulic_pressure_max + trend)
        M2 → cycle time drift          (cycle_time_drift)
        M3 → mold temperature drop + alarm code (mold_temp + alarm_codes)
  3. RECOVERY  (5s)  — values return to normal so red cards turn green

Run from backend/ with venv active:
    python -m data.demo_spike              # one cycle, ~35 seconds
    python -m data.demo_spike --loop       # forever, Ctrl+C to stop
    python -m data.demo_spike --loop --gap 10   # 10s pause between cycles

Watch http://localhost:3000:
    - Sparklines climb / fall in real time
    - Machine cards turn red, then green again
    - New alerts stream in via WebSocket the instant they fire
    - SavingsHero number ticks up after each alert
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import random
import signal
import sys
import time

import paho.mqtt.client as mqtt

sys.path.insert(0, ".")
from app.config import settings

log = logging.getLogger("spike")
random.seed()


def baseline_payload(machine_id: str, base_p: float, base_c: float, base_m: float, n: int) -> dict:
    drift = math.sin(n / 8.0) * 1.0
    return _payload(
        machine_id,
        hydraulic=base_p + drift + random.gauss(0, 0.5),
        cycle=base_c + random.gauss(0, 0.3),
        mold=base_m + random.gauss(0, 0.4),
        cycle_number=1000 + n,
    )


def spike_payload(
    machine_id: str,
    *,
    hydraulic: float,
    cycle: float,
    mold: float,
    cycle_number: int,
    alarms: list[str] | None = None,
    state: str = "running",
) -> dict:
    return _payload(machine_id, hydraulic, cycle, mold, cycle_number, alarms, state)


def _payload(machine_id: str, hydraulic: float, cycle: float, mold: float,
             cycle_number: int, alarms: list[str] | None = None,
             state: str = "running") -> dict:
    barrel = 215.0 + random.gauss(0, 0.5)
    return {
        "machine_id": machine_id,
        "machine_make": "haitian" if machine_id in ("M1", "M2") else "jsw",
        "machine_model": {"M1": "MA1200", "M2": "MA600", "M3": "J850AD"}.get(machine_id, "unknown"),
        "cycle_number": cycle_number,
        "cycle_time_sec": round(max(10.0, cycle), 2),
        "injection_time_sec": round(cycle * 0.13, 2),
        "hold_pressure_bar": round(hydraulic * 0.94, 2),
        "hold_time_sec": round(cycle * 0.10, 2),
        "cooling_time_sec": round(cycle * 0.58, 2),
        "mold_temp_celsius": round(mold, 1),
        "barrel_temp_zone1_celsius": round(barrel, 1),
        "barrel_temp_zone2_celsius": round(barrel + 5.0, 1),
        "barrel_temp_zone3_celsius": round(barrel + 10.0, 1),
        "shot_weight_grams": round(38.5 + random.gauss(0, 0.2), 2),
        "screw_position_mm": round(12.0 + random.gauss(0, 0.3), 1),
        "screw_speed_rpm": round(175 + random.gauss(0, 3)),
        "hydraulic_pressure_bar": round(max(0.0, hydraulic), 1),
        "motor_current_amps": round(max(0.0, 12.0 + (hydraulic - 142) * 0.08), 2),
        "machine_state": state,
        "alarm_codes": alarms or [],
    }


MACHINES = [
    # (id, baseline_pressure, baseline_cycle, baseline_mold)
    ("M1", 142.0, 32.0, 65.0),
    ("M2", 136.0, 28.0, 62.0),
    ("M3", 148.0, 40.0, 68.0),
]


def run_baseline(client, cycle_offset: int = 0) -> None:
    log.info("BASELINE — 30 normal readings")
    for n in range(30):
        for mid, bp, bc, bm in MACHINES:
            payload = baseline_payload(mid, bp, bc, bm, n + cycle_offset)
            client.publish(settings.machine_topic(mid), json.dumps(payload), qos=0)
        time.sleep(0.33)


def run_spike(client, cycle_offset: int = 0) -> None:
    log.info("SPIKE — anomalies on all 3 machines")
    SPIKE_TICKS = 30
    for i in range(SPIKE_TICKS):
        progress = (i + 1) / SPIKE_TICKS

        m1_pressure = 142.0 + progress * 38.0 + random.gauss(0, 0.6)
        m1_payload = spike_payload(
            "M1",
            hydraulic=m1_pressure,
            cycle=32.0 + random.gauss(0, 0.3),
            mold=65.0 + random.gauss(0, 0.4),
            cycle_number=cycle_offset + 100 + i,
        )

        m2_cycle = 28.0 + progress * 8.0 + random.gauss(0, 0.3)
        m2_payload = spike_payload(
            "M2",
            hydraulic=136.0 + random.gauss(0, 0.5),
            cycle=m2_cycle,
            mold=62.0 + random.gauss(0, 0.4),
            cycle_number=cycle_offset + 100 + i,
        )

        m3_mold = 68.0 - progress * 18.0 + random.gauss(0, 0.4)
        alarms = ["AL-23"] if i >= SPIKE_TICKS - 5 else []
        m3_payload = spike_payload(
            "M3",
            hydraulic=148.0 + random.gauss(0, 0.5),
            cycle=40.0 + random.gauss(0, 0.3),
            mold=m3_mold,
            cycle_number=cycle_offset + 100 + i,
            alarms=alarms,
        )

        client.publish(settings.machine_topic("M1"), json.dumps(m1_payload), qos=0)
        client.publish(settings.machine_topic("M2"), json.dumps(m2_payload), qos=0)
        client.publish(settings.machine_topic("M3"), json.dumps(m3_payload), qos=0)

        log.info("  tick %2d/%d  M1=%5.1f bar  M2=%5.1fs  M3=%5.1f°C  %s",
                 i + 1, SPIKE_TICKS,
                 m1_payload["hydraulic_pressure_bar"],
                 m2_payload["cycle_time_sec"],
                 m3_payload["mold_temp_celsius"],
                 "[ALARM]" if alarms else "")
        time.sleep(0.66)


def run_recovery(client, cycle_offset: int = 0) -> None:
    """Send 15 normal readings to pull values back below thresholds — turns
    machine cards green again so the next spike is visually obvious."""
    log.info("RECOVERY — values returning to normal")
    for n in range(15):
        for mid, bp, bc, bm in MACHINES:
            payload = baseline_payload(mid, bp, bc, bm, n + cycle_offset)
            client.publish(settings.machine_topic(mid), json.dumps(payload), qos=0)
        time.sleep(0.33)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--loop", action="store_true",
                        help="Run baseline → spike → recovery on repeat (Ctrl+C to stop)")
    parser.add_argument("--gap", type=float, default=5.0,
                        help="Seconds to pause between cycles in --loop mode")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"spike-{random.randint(1000,9999)}")
    client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=30)
    client.loop_start()
    log.info("Connected to %s:%s", settings.mqtt_broker, settings.mqtt_port)

    stop = {"flag": False}
    def _sig(*_): stop["flag"] = True
    signal.signal(signal.SIGINT, _sig)
    signal.signal(signal.SIGTERM, _sig)

    cycle = 0
    try:
        while True:
            offset = cycle * 1000
            log.info("══════════ CYCLE %d ══════════", cycle + 1)
            run_baseline(client, offset)
            if stop["flag"]: break
            run_spike(client, offset)
            if stop["flag"]: break
            run_recovery(client, offset)
            if stop["flag"]: break

            if not args.loop:
                break

            cycle += 1
            log.info("Sleeping %ss before next cycle…", args.gap)
            for _ in range(int(args.gap * 10)):
                if stop["flag"]: break
                time.sleep(0.1)
            if stop["flag"]: break

    finally:
        log.info("Stopping. Total cycles run: %d", cycle + (0 if stop["flag"] else 1))
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
