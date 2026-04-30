"""POST /api/chat — OpenAI with function calling.

Tools:
  get_current_status(machine_id) → latest reading + health
  get_recent_anomalies(machine_id, hours) → list of anomalies
  list_machines() → machine ids and names

System prompt instructs language matching (Gujarati/Hindi/English).
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException
from openai import OpenAI
from sqlmodel import Session, select

from app.config import settings
from app.db import get_engine
from app.models import Anomaly, Machine, Reading
from app.schemas import ChatRequest, ChatResponse

log = logging.getLogger("chat")
router = APIRouter(prefix="/api/chat", tags=["chat"])

_SYSTEM = (
    "You are FactoryPulse AI — a maintenance assistant for a small Gujarat plastic injection "
    "molding shop. You have access to real-time sensor data from the factory's presses. "
    "Always reply in the same language the user writes in. If the user writes in Gujarati, "
    "reply in Gujarati (ગુજરાતી). If Hindi, reply in Hindi. If English, reply in English. "
    "Be concise and helpful. Use simple words — your audience is a factory owner. "
    "When you see anomalies, explain clearly WHAT is wrong and WHAT to do. "
    "Never make up sensor values — use the tools to get real data."
)

_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_status",
            "description": "Get the latest telemetry reading and health status for a specific machine.",
            "parameters": {
                "type": "object",
                "properties": {
                    "machine_id": {"type": "string", "description": "Machine ID, e.g. M1, M2, M3 (the user may say 'Machine 1' — translate that to M1)"}
                },
                "required": ["machine_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_recent_anomalies",
            "description": "Get anomalies detected on a machine in the last N hours.",
            "parameters": {
                "type": "object",
                "properties": {
                    "machine_id": {"type": "string"},
                    "hours": {"type": "number", "description": "Look-back window in hours (default 24)"},
                },
                "required": ["machine_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_machines",
            "description": "List all machines in this factory with their current status.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]


def _get_current_status(machine_id: str) -> dict:
    with Session(get_engine()) as s:
        m = s.get(Machine, machine_id)
        if not m:
            return {"error": f"Machine {machine_id} not found"}
        r = s.exec(
            select(Reading)
            .where(Reading.machine_id == machine_id)
            .order_by(Reading.timestamp.desc())  # type: ignore[attr-defined]
            .limit(1)
        ).first()
        if not r:
            return {"machine_id": machine_id, "status": "no data yet"}
        return {
            "machine_id": machine_id,
            "machine_name": m.name,
            "hydraulic_pressure_bar": r.hydraulic_pressure_bar,
            "safe_hydraulic_max": m.safe_hydraulic_max,
            "cycle_time_sec": r.cycle_time_sec,
            "baseline_cycle_sec": m.baseline_cycle_sec,
            "mold_temp_celsius": r.mold_temp_celsius,
            "mold_temp_band": f"{m.mold_temp_min}–{m.mold_temp_max}°C",
            "shot_weight_grams": r.shot_weight_grams,
            "motor_current_amps": r.motor_current_amps,
            "machine_state": r.machine_state,
            "is_anomaly": r.is_anomaly,
            "last_updated": r.timestamp.isoformat(),
        }


def _get_recent_anomalies(machine_id: str, hours: float = 24.0) -> list[dict]:
    cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=hours)
    with Session(get_engine()) as s:
        rows = s.exec(
            select(Anomaly)
            .where(Anomaly.machine_id == machine_id)
            .where(Anomaly.timestamp >= cutoff)
            .order_by(Anomaly.timestamp.desc())  # type: ignore[attr-defined]
            .limit(10)
        ).all()
        return [
            {
                "severity": a.severity,
                "reason": a.reason,
                "failure_mode": a.failure_mode,
                "time_to_failure_hours": a.time_to_failure_hours,
                "estimated_savings_inr": a.estimated_savings_inr,
                "recommended_action": a.recommended_action,
                "rule_triggered": a.rule_triggered,
                "timestamp": a.timestamp.isoformat(),
            }
            for a in rows
        ]


def _list_machines() -> list[dict]:
    with Session(get_engine()) as s:
        machines = s.exec(select(Machine)).all()
        result = []
        for m in machines:
            r = s.exec(
                select(Reading)
                .where(Reading.machine_id == m.id)
                .order_by(Reading.timestamp.desc())  # type: ignore[attr-defined]
                .limit(1)
            ).first()
            result.append({
                "machine_id": m.id,
                "name": m.name,
                "state": r.machine_state if r else "unknown",
                "is_anomaly": r.is_anomaly if r else False,
                "last_updated": r.timestamp.isoformat() if r else None,
            })
        return result


def _run_tool(name: str, tool_input: dict) -> str:
    if name == "get_current_status":
        return json.dumps(_get_current_status(tool_input["machine_id"]))
    elif name == "get_recent_anomalies":
        return json.dumps(_get_recent_anomalies(
            tool_input["machine_id"], tool_input.get("hours", 24.0)
        ))
    elif name == "list_machines":
        return json.dumps(_list_machines())
    return json.dumps({"error": f"Unknown tool {name}"})


@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest):
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="OPENAI_API_KEY not configured")

    client = OpenAI(api_key=settings.openai_api_key)
    messages: list[dict] = [
        {"role": "system", "content": _SYSTEM},
        {"role": "user", "content": req.message},
    ]
    all_tool_calls: list[dict] = []

    # Agentic loop — keep going until the model stops requesting tools
    for _ in range(5):
        response = client.chat.completions.create(
            model=settings.openai_model,
            max_tokens=1024,
            tools=_TOOLS,                # type: ignore[arg-type]
            messages=messages,           # type: ignore[arg-type]
        )

        msg = response.choices[0].message

        if msg.tool_calls:
            # Append the assistant turn that requested tools
            messages.append({
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                    }
                    for tc in msg.tool_calls
                ],
            })

            for tc in msg.tool_calls:
                try:
                    tool_input = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    tool_input = {}
                result_text = _run_tool(tc.function.name, tool_input)
                all_tool_calls.append({
                    "tool": tc.function.name,
                    "input": tool_input,
                    "result": result_text,
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result_text,
                })
        else:
            return ChatResponse(
                session_id=req.session_id,
                reply=(msg.content or "").strip(),
                tool_calls=all_tool_calls,
            )

    return ChatResponse(
        session_id=req.session_id,
        reply="Sorry, I couldn't process that request.",
        tool_calls=all_tool_calls,
    )
