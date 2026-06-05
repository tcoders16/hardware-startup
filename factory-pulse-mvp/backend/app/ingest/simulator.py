"""Injection molding press simulator.

Publishes realistic telemetry every 2 seconds for 3 Haitian/JSW presses.
Normal mode emits plausible values with slow sinusoidal drift + gaussian noise.
Anomaly flags:
  --anomaly-pressure P1  → hydraulic pressure slowly climbs on P1 (pump degradation)
  --anomaly-cycle    P2  → cycle time drifts +20% on P2 (cooling issue)
  --anomaly-mold     P3  → mold temperature drops below safe band on P3

Usage:
    python -m app.ingest.simulator
    python -m app.ingest.simulator --anomaly-pressure P1
    python -m app.ingest.simulator --anomaly-cycle P2
    python -m app.ingest.simulator --anomaly-mold P3
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import random
import signal
import time
from dataclasses import dataclass, field

import paho.mqtt.client as mqtt

from app.config import settings

log = logging.getLogger("simulator")


@dataclass
class PressState:
    id: str
    # Baseline values
    base_hydraulic_bar: float
    base_cycle_sec: float
    base_mold_temp: float
    base_barrel_temp: float  # zone 1; zones 2/3 offset +5°C, +10°C
    base_shot_weight_grams: float

    cycle_count: int = 0
    t0: float = field(default_factory=time.time)

    # Anomaly drift accumulators (incremented each tick)
    _pressure_drift: float = 0.0
    _cycle_drift: float = 0.0
    _mold_drift: float = 0.0

    def sample(
        self,
        now: float,
        anomaly_pressure: bool,
        anomaly_cycle: bool,
        anomaly_mold: bool,
    ) -> dict:
        self.cycle_count += 1

        # --- base drift: slow sinusoid + noise ---
        t = now - self.t0
        drift = math.sin(t / 45.0) * 1.5

        # Hydraulic pressure
        # When --anomaly-pressure flag is set, drift climbs 0.10 bar per 2-sec cycle.
        # This is DEMO TIME COMPRESSION: a real Haitian pump drifts ~5 bar over 24h
        # (~0.0001 bar/cycle). We accelerate by 1000x so a customer watching a 2-min
        # demo sees the full degradation pattern that would unfold over days in real life.
        if anomaly_pressure:
            self._pressure_drift = min(self._pressure_drift + 0.10, 25.0)
        pressure = self.base_hydraulic_bar + drift + self._pressure_drift + random.gauss(0, 0.5)

        # Cycle time
        if anomaly_cycle:
            self._cycle_drift = min(self._cycle_drift + 0.015, 7.5)
        cycle = self.base_cycle_sec + self._cycle_drift + random.gauss(0, 0.3)

        # Injection time = ~13% of cycle
        inj = cycle * 0.13 + random.gauss(0, 0.05)
        # Hold time = ~10% of cycle
        hold_t = cycle * 0.10 + random.gauss(0, 0.03)
        # Cooling = ~58% of cycle
        cool = cycle * 0.58 + random.gauss(0, 0.2)

        # Mold temperature
        if anomaly_mold:
            self._mold_drift = min(self._mold_drift + 0.06, 12.0)
        mold_temp = self.base_mold_temp - self._mold_drift + drift * 0.5 + random.gauss(0, 0.4)

        # Barrel temperatures
        b1 = self.base_barrel_temp + random.gauss(0, 0.6)
        b2 = b1 + 5.0 + random.gauss(0, 0.4)
        b3 = b1 + 10.0 + random.gauss(0, 0.4)

        # Shot weight — small variance around baseline
        shot = self.base_shot_weight_grams + random.gauss(0, 0.15)

        # Hold pressure ≈ 94% of hydraulic
        hold_p = pressure * 0.94 + random.gauss(0, 0.3)

        # Motor current increases with pressure
        motor = 12.0 + (pressure - self.base_hydraulic_bar) * 0.08 + random.gauss(0, 0.2)

        state = "running"
        alarms: list[str] = []

        return {
            "machine_id": self.id,
            "machine_make": "haitian" if self.id in ("M1", "M2") else "jsw",
            "machine_model": {"M1": "MA1200", "M2": "MA600", "M3": "J850AD"}.get(self.id, "unknown"),
            "cycle_number": self.cycle_count,
            "cycle_time_sec": round(max(10.0, cycle), 2),
            "injection_time_sec": round(max(0.5, inj), 2),
            "hold_pressure_bar": round(max(0.0, hold_p), 2),
            "hold_time_sec": round(max(0.3, hold_t), 2),
            "cooling_time_sec": round(max(5.0, cool), 2),
            "mold_temp_celsius": round(mold_temp, 1),
            "barrel_temp_zone1_celsius": round(b1, 1),
            "barrel_temp_zone2_celsius": round(b2, 1),
            "barrel_temp_zone3_celsius": round(b3, 1),
            "shot_weight_grams": round(max(1.0, shot), 2),
            "screw_position_mm": round(12.0 + random.gauss(0, 0.3), 1),
            "screw_speed_rpm": round(175 + random.gauss(0, 3), 0),
            "hydraulic_pressure_bar": round(max(0.0, pressure), 1),
            "motor_current_amps": round(max(0.0, motor), 2),
            "machine_state": state,
            "alarm_codes": alarms,
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--anomaly-pressure", type=str, default=None,
                        help="Machine id to inject rising hydraulic pressure (pump degradation)")
    parser.add_argument("--anomaly-cycle", type=str, default=None,
                        help="Machine id to inject cycle time drift (cooling issue)")
    parser.add_argument("--anomaly-mold", type=str, default=None,
                        help="Machine id to inject mold temperature drop")
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    presses = [
        PressState("M1", base_hydraulic_bar=142.0, base_cycle_sec=32.0,
                   base_mold_temp=65.0, base_barrel_temp=215.0, base_shot_weight_grams=38.5),
        PressState("M2", base_hydraulic_bar=136.0, base_cycle_sec=28.0,
                   base_mold_temp=62.0, base_barrel_temp=210.0, base_shot_weight_grams=22.0),
        PressState("M3", base_hydraulic_bar=148.0, base_cycle_sec=40.0,
                   base_mold_temp=68.0, base_barrel_temp=220.0, base_shot_weight_grams=55.0),
    ]

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sim-{random.randint(1000, 9999)}")
    client.connect(settings.mqtt_broker, settings.mqtt_port, keepalive=30)
    client.loop_start()

    stop = {"flag": False}

    def _sigint(*_):
        stop["flag"] = True
    signal.signal(signal.SIGINT, _sigint)
    signal.signal(signal.SIGTERM, _sigint)

    log.info("Simulator → %s:%s  anomaly-pressure=%s  anomaly-cycle=%s  anomaly-mold=%s",
             settings.mqtt_broker, settings.mqtt_port,
             args.anomaly_pressure, args.anomaly_cycle, args.anomaly_mold)

    try:
        while not stop["flag"]:
            t = time.time()
            for press in presses:
                payload = press.sample(
                    t,
                    anomaly_pressure=(args.anomaly_pressure == press.id),
                    anomaly_cycle=(args.anomaly_cycle == press.id),
                    anomaly_mold=(args.anomaly_mold == press.id),
                )
                topic = settings.machine_topic(press.id)
                client.publish(topic, json.dumps(payload), qos=0)
                log.info("%s hydraulic=%.1f bar  cycle=%.1fs  mold=%.1f°C",
                         press.id,
                         payload["hydraulic_pressure_bar"],
                         payload["cycle_time_sec"],
                         payload["mold_temp_celsius"])
            time.sleep(args.interval)
    finally:
        client.loop_stop()
        client.disconnect()
        log.info("Simulator stopped.")


if __name__ == "__main__":
    main()
