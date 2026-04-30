from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlmodel import Session, select

from app.db import get_engine
from app.models import Anomaly
from app.schemas import AnomalyOut

router = APIRouter(prefix="/api/anomalies", tags=["anomalies"])


@router.get("/", response_model=list[AnomalyOut])
def list_anomalies(limit: int = 50):
    with Session(get_engine()) as s:
        rows = s.exec(
            select(Anomaly)
            .order_by(Anomaly.timestamp.desc())  # type: ignore[attr-defined]
            .limit(limit)
        ).all()
        return rows


@router.get("/{machine_id}", response_model=list[AnomalyOut])
def machine_anomalies(machine_id: str, limit: int = 20):
    with Session(get_engine()) as s:
        rows = s.exec(
            select(Anomaly)
            .where(Anomaly.machine_id == machine_id)
            .order_by(Anomaly.timestamp.desc())  # type: ignore[attr-defined]
            .limit(limit)
        ).all()
        return rows
