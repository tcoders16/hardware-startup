"""Savings router — converts technical anomalies into rupees saved.

This is the ROI module: the single feature that flips
'is it worth ₹4,999/month?' to 'obviously yes'.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter
from sqlmodel import Session, select

from app.db import get_engine
from app.models import Anomaly
from app.schemas import SavingsBreakdownItem, WeeklySavings

router = APIRouter(prefix="/api/savings", tags=["savings"])


@router.get("/weekly", response_model=WeeklySavings)
def weekly_savings(days: int = 7):
    """Sum savings across last N days, grouped by rule type and machine."""
    end = datetime.utcnow()
    start = end - timedelta(days=days)

    with Session(get_engine()) as s:
        rows = s.exec(
            select(Anomaly)
            .where(Anomaly.timestamp >= start)
            .order_by(Anomaly.estimated_savings_inr.desc())  # type: ignore[attr-defined]
        ).all()

    # Group by (rule_triggered, machine_id)
    groups: dict[tuple[str, str], dict] = defaultdict(
        lambda: {"count": 0, "total_inr": 0, "failure_mode": None}
    )
    for a in rows:
        key = (a.rule_triggered or "unknown", a.machine_id)
        groups[key]["count"] += 1
        groups[key]["total_inr"] += a.estimated_savings_inr
        groups[key]["failure_mode"] = a.failure_mode

    breakdown = [
        SavingsBreakdownItem(
            rule_triggered=rule,
            failure_mode=g["failure_mode"],
            machine_id=machine,
            count=g["count"],
            total_inr=g["total_inr"],
        )
        for (rule, machine), g in sorted(
            groups.items(), key=lambda x: x[1]["total_inr"], reverse=True
        )
    ]

    return WeeklySavings(
        total_inr=sum(a.estimated_savings_inr for a in rows),
        alert_count=len(rows),
        period_start=start,
        period_end=end,
        breakdown=breakdown,
        top_savings=rows[:5],   # 5 biggest individual catches
    )
