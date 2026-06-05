"""Async MQTT subscriber.

Per-message flow:
  1. Validate payload
  2. Persist Reading + Anomaly rows (in a single DB session)
  3. Build a plain-dict event INSIDE the session (avoids detached-ORM bugs)
  4. Broadcast to WebSocket clients
  5. Fire-and-forget alert composition for any anomalies
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Awaitable, Callable, Optional

import paho.mqtt.client as mqtt
from sqlmodel import Session, select

from app.config import settings
from app.db import get_engine
from app.models import Anomaly, Machine, Reading
from app.schemas import TelemetryPayload

log = logging.getLogger("mqtt_ingestor")

BroadcastHook = Callable[[dict], Awaitable[None]]


class MQTTIngestor:
    def __init__(self, broadcast: Optional[BroadcastHook] = None) -> None:
        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2, client_id="kavach-ingestor"
        )
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._broadcast = broadcast
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        log.info("MQTT connected rc=%s, subscribing %s", reason_code, settings.telemetry_topic)
        client.subscribe(settings.telemetry_topic, qos=0)

    def _on_message(self, client, userdata, msg):
        try:
            raw = json.loads(msg.payload.decode("utf-8"))
            tel = TelemetryPayload(**raw)
        except Exception as e:
            log.warning("Bad MQTT payload on %s: %s", msg.topic, e)
            return

        try:
            event, anomaly_payloads = self._persist(tel)
        except Exception as e:
            log.exception("persist failed: %s", e)
            return

        if event is None:
            return

        # Broadcast event to all connected dashboards
        if self._broadcast and self._loop:
            asyncio.run_coroutine_threadsafe(self._broadcast(event), self._loop)

        # Fire-and-forget alert composition
        if anomaly_payloads and self._loop:
            for ap in anomaly_payloads:
                asyncio.run_coroutine_threadsafe(_compose_async(ap), self._loop)

    def _persist(self, tel: TelemetryPayload) -> tuple[Optional[dict], list[dict]]:
        """Insert reading, run rules, write anomalies. Returns (event_dict, alert_payloads).

        Both returns are plain dicts — no ORM instances escape the session, so
        the MQTT thread never hits DetachedInstanceError.
        """
        from app.ml.rules import check_rules
        from app.ml.rule_profiles import get_profile

        with Session(get_engine()) as s:
            machine = s.get(Machine, tel.machine_id)
            if machine is None:
                log.warning("Unknown machine_id %s — skipping", tel.machine_id)
                return None, []

            reading = Reading(
                machine_id=tel.machine_id,
                cycle_number=tel.cycle_number,
                cycle_time_sec=tel.cycle_time_sec,
                injection_time_sec=tel.injection_time_sec,
                hold_pressure_bar=tel.hold_pressure_bar,
                hold_time_sec=tel.hold_time_sec,
                cooling_time_sec=tel.cooling_time_sec,
                mold_temp_celsius=tel.mold_temp_celsius,
                barrel_temp_zone1_celsius=tel.barrel_temp_zone1_celsius,
                barrel_temp_zone2_celsius=tel.barrel_temp_zone2_celsius,
                barrel_temp_zone3_celsius=tel.barrel_temp_zone3_celsius,
                shot_weight_grams=tel.shot_weight_grams,
                screw_position_mm=tel.screw_position_mm,
                screw_speed_rpm=tel.screw_speed_rpm,
                hydraulic_pressure_bar=tel.hydraulic_pressure_bar,
                motor_current_amps=tel.motor_current_amps,
                machine_state=tel.machine_state,
                alarm_codes=json.dumps(tel.alarm_codes),
            )
            s.add(reading)
            s.flush()

            # Pull last 200 readings for trend rules (~6.6 min of history at 2s/cycle).
            # Wide enough to spot slow pump degradation without polluting the baseline.
            recent = s.exec(
                select(Reading)
                .where(Reading.machine_id == tel.machine_id)
                .order_by(Reading.timestamp.desc())  # type: ignore[attr-defined]
                .limit(200)
            ).all()
            recent = list(reversed(recent))

            violations, pump_risk = check_rules(machine, reading, recent)

            anomaly_dicts: list[dict] = []
            alert_payloads: list[dict] = []
            machine_name = machine.name
            language = settings.alert_language

            if violations:
                reading.is_anomaly = True
                for v in violations:
                    rule = v.get("rule_triggered")
                    profile = get_profile(rule)

                    a = Anomaly(
                        machine_id=tel.machine_id,
                        reading_id=reading.id,
                        severity=v["severity"],
                        reason=v["reason"],
                        rule_triggered=rule,
                        failure_mode=profile["failure_mode"] if profile else None,
                        time_to_failure_hours=profile["time_to_failure_hours"] if profile else None,
                        recommended_action=(
                            profile["actions"].get(language) or profile["actions"]["english"]
                            if profile else None
                        ),
                        estimated_savings_inr=profile["estimated_savings_inr"] if profile else 0,
                    )
                    s.add(a)
                    s.flush()
                    log.warning("ANOMALY %s [%s] ₹%s: %s",
                                tel.machine_id, v["severity"],
                                f"{a.estimated_savings_inr:,}", v["reason"])

                    anomaly_dicts.append({
                        "id": a.id,
                        "machine_id": a.machine_id,
                        "severity": a.severity,
                        "reason": a.reason,
                        "rule_triggered": a.rule_triggered,
                        "failure_mode": a.failure_mode,
                        "time_to_failure_hours": a.time_to_failure_hours,
                        "recommended_action": a.recommended_action,
                        "estimated_savings_inr": a.estimated_savings_inr,
                        "timestamp": a.timestamp.isoformat(),
                    })

                    # Suppression check happens inside _compose_async
                    alert_payloads.append({
                        "anomaly_id": a.id,
                        "machine_id": a.machine_id,
                        "machine_name": machine_name,
                        "rule_triggered": a.rule_triggered,
                        "language": language,
                    })

            s.commit()

            # Build event dict INSIDE the session — values are eagerly read here
            event = {
                "type": "reading",
                "machine_id": reading.machine_id,
                "cycle_number": reading.cycle_number,
                "hydraulic_pressure_bar": reading.hydraulic_pressure_bar,
                "cycle_time_sec": reading.cycle_time_sec,
                "mold_temp_celsius": reading.mold_temp_celsius,
                "shot_weight_grams": reading.shot_weight_grams,
                "motor_current_amps": reading.motor_current_amps,
                "machine_state": reading.machine_state,
                "is_anomaly": reading.is_anomaly,
                "timestamp": reading.timestamp.isoformat(),
            }

            # Sprint 1 — attach the ML pump-risk snapshot so the dashboard
            # can render the gauge live, even when no rule has fired yet.
            if pump_risk:
                event["pump_risk"] = pump_risk
            if anomaly_dicts:
                event["anomalies"] = [
                    {
                        "id": a["id"],
                        "machine_id": a["machine_id"],
                        "severity": a["severity"],
                        "reason": a["reason"],
                        "rule_triggered": a["rule_triggered"],
                        "failure_mode": a["failure_mode"],
                        "time_to_failure_hours": a["time_to_failure_hours"],
                        "recommended_action": a["recommended_action"],
                        "estimated_savings_inr": a["estimated_savings_inr"],
                        "timestamp": a["timestamp"],
                    }
                    for a in anomaly_dicts
                ]

            return event, alert_payloads

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._client.connect_async(settings.mqtt_broker, settings.mqtt_port, keepalive=30)
        self._client.loop_start()
        log.info("MQTT ingestor started on %s:%s", settings.mqtt_broker, settings.mqtt_port)

    async def stop(self) -> None:
        self._client.loop_stop()
        self._client.disconnect()
        log.info("MQTT ingestor stopped")


async def _compose_async(payload: dict) -> None:
    """Look up the anomaly + suppression check + call OpenAI + send WhatsApp."""
    from app.alerts.composer import _should_suppress, compose_and_send
    from app.db import get_engine
    from app.models import Anomaly

    rule = payload.get("rule_triggered") or ""
    if _should_suppress(payload["machine_id"], rule):
        return

    with Session(get_engine()) as s:
        a = s.get(Anomaly, payload["anomaly_id"])
        if a is None:
            return

    loop = asyncio.get_running_loop()
    await loop.run_in_executor(
        None,
        lambda: compose_and_send(a, payload["machine_name"], payload["language"]),
    )
