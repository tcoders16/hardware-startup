from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TelemetryPayload(BaseModel):
    """Injection molding press telemetry — published by edge gateway or simulator."""
    machine_id: str
    machine_make: str = "haitian"
    machine_model: str = "MA1200"
    timestamp_utc: Optional[datetime] = None
    cycle_number: int = 0

    cycle_time_sec: float
    injection_time_sec: float
    hold_pressure_bar: float
    hold_time_sec: float
    cooling_time_sec: float
    mold_temp_celsius: float
    barrel_temp_zone1_celsius: float
    barrel_temp_zone2_celsius: float
    barrel_temp_zone3_celsius: float
    shot_weight_grams: float
    screw_position_mm: float
    screw_speed_rpm: float
    hydraulic_pressure_bar: float
    motor_current_amps: float
    machine_state: str = "running"
    alarm_codes: list[str] = Field(default_factory=list)


class MachineOut(BaseModel):
    id: str
    device_id: str
    serial_number: str
    name: str
    make: str
    model_name: str
    year: int = 2023
    safe_hydraulic_max: float
    baseline_cycle_sec: float
    current_status: str = "unknown"
    health: str = "unknown"  # green | yellow | red | unknown
    last_hydraulic_pressure_bar: Optional[float] = None
    last_cycle_time_sec: Optional[float] = None
    last_mold_temp_celsius: Optional[float] = None
    last_updated: Optional[datetime] = None


class ReadingOut(BaseModel):
    id: int
    machine_id: str
    cycle_number: int
    cycle_time_sec: float
    hydraulic_pressure_bar: float
    mold_temp_celsius: float
    shot_weight_grams: float
    barrel_temp_zone1_celsius: float
    motor_current_amps: float
    machine_state: str
    is_anomaly: bool
    timestamp: datetime


class AnomalyOut(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    machine_id: str
    reading_id: Optional[int]
    severity: str
    reason: str
    rule_triggered: Optional[str]
    failure_mode: Optional[str] = None
    time_to_failure_hours: Optional[int] = None
    recommended_action: Optional[str] = None
    estimated_savings_inr: int = 0
    timestamp: datetime


class SavingsBreakdownItem(BaseModel):
    rule_triggered: Optional[str]
    failure_mode: Optional[str]
    machine_id: str
    count: int
    total_inr: int


class WeeklySavings(BaseModel):
    total_inr: int
    alert_count: int
    period_start: datetime
    period_end: datetime
    breakdown: list[SavingsBreakdownItem]
    top_savings: list[AnomalyOut]


class ChatRequest(BaseModel):
    session_id: str = Field(default="default")
    message: str
    language: str = "gujarati"


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: list[dict] = []
