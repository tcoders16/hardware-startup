from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from app.db import get_engine
from app.models import Machine, Reading
from app.schemas import MachineOut, ReadingOut

router = APIRouter(prefix="/api/machines", tags=["machines"])


def _health(machine: Machine, latest: Reading | None) -> str:
    if latest is None:
        return "unknown"
    violations: list[str] = []
    if latest.hydraulic_pressure_bar > machine.safe_hydraulic_max:
        violations.append("pressure")
    if latest.mold_temp_celsius < machine.mold_temp_min or latest.mold_temp_celsius > machine.mold_temp_max:
        violations.append("mold_temp")
    if latest.machine_state == "stopped":
        violations.append("stopped")
    if latest.is_anomaly:
        violations.append("anomaly")
    if not violations:
        return "green"
    if len(violations) == 1 and "anomaly" in violations:
        return "yellow"
    return "red"


@router.get("/", response_model=list[MachineOut])
def list_machines():
    with Session(get_engine()) as s:
        machines = s.exec(select(Machine)).all()
        result = []
        for m in machines:
            latest = s.exec(
                select(Reading)
                .where(Reading.machine_id == m.id)
                .order_by(Reading.timestamp.desc())  # type: ignore[attr-defined]
                .limit(1)
            ).first()
            result.append(MachineOut(
                id=m.id,
                device_id=m.device_id,
                serial_number=m.serial_number,
                name=m.name,
                make=m.make,
                model_name=m.model_name,
                year=m.year,
                safe_hydraulic_max=m.safe_hydraulic_max,
                baseline_cycle_sec=m.baseline_cycle_sec,
                current_status=latest.machine_state if latest else "unknown",
                health=_health(m, latest),
                last_hydraulic_pressure_bar=latest.hydraulic_pressure_bar if latest else None,
                last_cycle_time_sec=latest.cycle_time_sec if latest else None,
                last_mold_temp_celsius=latest.mold_temp_celsius if latest else None,
                last_updated=latest.timestamp if latest else None,
            ))
        return result


@router.get("/{machine_id}/telemetry", response_model=list[ReadingOut])
def get_telemetry(machine_id: str, limit: int = 120):
    with Session(get_engine()) as s:
        m = s.get(Machine, machine_id)
        if not m:
            raise HTTPException(status_code=404, detail="Machine not found")
        rows = s.exec(
            select(Reading)
            .where(Reading.machine_id == machine_id)
            .order_by(Reading.timestamp.desc())  # type: ignore[attr-defined]
            .limit(limit)
        ).all()
        return list(reversed(rows))
