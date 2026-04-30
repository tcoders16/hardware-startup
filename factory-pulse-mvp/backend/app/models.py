from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.utcnow()


class Machine(SQLModel, table=True):
    # Slug — used in URLs, MQTT topics, foreign keys.
    # Format: "M1", "M2", ..., "M99". URL/topic-safe, lowercase used internally too.
    id: str = Field(primary_key=True)

    # IoT device identifier — assigned by edge gateway when this machine is
    # provisioned. Globally unique. Used for X.509 cert binding in production.
    # Format: "dev-{12 hex chars}", e.g. "dev-7a2f4b9c81d3"
    device_id: str = Field(index=True, unique=True)

    # Manufacturer's serial number, format like "HM1200-2023-04752"
    serial_number: str = Field(default="")

    # User-facing display name. Editable in onboarding ("Machine 1",
    # "Big Haitian", "પ્રેસ ૧", "Mahesh's machine", etc.)
    name: str

    # Make/model — used for register-map lookup at the edge driver
    make: str = "haitian"
    model_name: str = "MA1200"
    year: int = 2023

    # Safe operating limits — used by rules engine
    safe_hydraulic_max: float = 160.0
    baseline_cycle_sec: float = 35.0
    mold_temp_min: float = 55.0
    mold_temp_max: float = 75.0
    baseline_shot_weight_grams: float = 40.0

    # Edge connection metadata — what protocol/IP the gateway should poll
    protocol: str = "modbus"           # modbus | opcua | euromap63
    protocol_host: Optional[str] = None
    protocol_port: Optional[int] = None

    created_at: datetime = Field(default_factory=utcnow)


class Reading(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    machine_id: str = Field(index=True)
    cycle_number: int = 0
    cycle_time_sec: float = 0.0
    injection_time_sec: float = 0.0
    hold_pressure_bar: float = 0.0
    hold_time_sec: float = 0.0
    cooling_time_sec: float = 0.0
    mold_temp_celsius: float = 0.0
    barrel_temp_zone1_celsius: float = 0.0
    barrel_temp_zone2_celsius: float = 0.0
    barrel_temp_zone3_celsius: float = 0.0
    shot_weight_grams: float = 0.0
    screw_position_mm: float = 0.0
    screw_speed_rpm: float = 0.0
    hydraulic_pressure_bar: float = 0.0
    motor_current_amps: float = 0.0
    machine_state: str = "running"
    alarm_codes: str = "[]"
    is_anomaly: bool = False
    timestamp: datetime = Field(default_factory=utcnow, index=True)


class Anomaly(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    machine_id: str = Field(index=True)
    reading_id: Optional[int] = None
    severity: str
    reason: str
    rule_triggered: Optional[str] = None

    failure_mode: Optional[str] = None
    time_to_failure_hours: Optional[int] = None
    recommended_action: Optional[str] = None
    estimated_savings_inr: int = 0

    whatsapp_sent: bool = False
    timestamp: datetime = Field(default_factory=utcnow, index=True)


class ChatMessage(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    session_id: str = Field(index=True)
    role: str
    content: str
    tool_calls: Optional[str] = None
    timestamp: datetime = Field(default_factory=utcnow)
