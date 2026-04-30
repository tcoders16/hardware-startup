from __future__ import annotations

import uuid
from contextlib import contextmanager
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

from app.config import settings
from app import models  # noqa: F401 — ensures all tables are registered

_engine = create_engine(
    f"sqlite:///{settings.db_path}",
    echo=False,
    connect_args={"check_same_thread": False},
)


def init_db() -> None:
    SQLModel.metadata.create_all(_engine)
    _seed_machines()


# ---------------------------------------------------------------
# Machine factory — IoT-style provisioning helper. Adding a new
# customer machine = one line in DEFAULT_MACHINES.
# ---------------------------------------------------------------

def make_machine(
    slot: int,
    *,
    make: str,
    model: str,
    year: int,
    serial_prefix: str,
    safe_hydraulic_max: float,
    baseline_cycle_sec: float,
    mold_temp_min: float,
    mold_temp_max: float,
    baseline_shot_weight_grams: float,
    protocol: str = "modbus",
    protocol_host: str | None = None,
    protocol_port: int | None = 502,
):
    """Build a Machine row with realistic IoT identifiers.

    - id:           "M1", "M2", ... (URL/MQTT slug)
    - device_id:    "dev-<12 hex>" (deterministic from slot for demo;
                    in production this is generated at edge provisioning)
    - serial:       "<prefix>-<year>-<5-digit slot>"
    - name:         "Machine N" (user-editable later)
    """
    from app.models import Machine

    # Deterministic device_id for demo so re-seeding is stable.
    # In production this would be UUID4 issued at first cert handshake.
    rng = uuid.uuid5(uuid.NAMESPACE_DNS, f"solanki-polymers.machine.{slot}")
    device_id = f"dev-{rng.hex[:12]}"

    return Machine(
        id=f"M{slot}",
        device_id=device_id,
        serial_number=f"{serial_prefix}-{year}-{slot:05d}",
        name=f"Machine {slot}",
        make=make,
        model_name=model,
        year=year,
        safe_hydraulic_max=safe_hydraulic_max,
        baseline_cycle_sec=baseline_cycle_sec,
        mold_temp_min=mold_temp_min,
        mold_temp_max=mold_temp_max,
        baseline_shot_weight_grams=baseline_shot_weight_grams,
        protocol=protocol,
        protocol_host=protocol_host or f"192.168.1.{100 + slot}",
        protocol_port=protocol_port,
    )


# Add a new machine = one line here.
DEFAULT_MACHINES = [
    dict(slot=1, make="haitian", model="MA1200", year=2023, serial_prefix="HM1200",
         safe_hydraulic_max=160.0, baseline_cycle_sec=32.0,
         mold_temp_min=58.0, mold_temp_max=72.0, baseline_shot_weight_grams=38.0),

    dict(slot=2, make="haitian", model="MA600",  year=2022, serial_prefix="HM600",
         safe_hydraulic_max=150.0, baseline_cycle_sec=28.0,
         mold_temp_min=55.0, mold_temp_max=70.0, baseline_shot_weight_grams=22.0),

    dict(slot=3, make="jsw",     model="J850AD", year=2024, serial_prefix="JS850",
         safe_hydraulic_max=165.0, baseline_cycle_sec=40.0,
         mold_temp_min=60.0, mold_temp_max=78.0, baseline_shot_weight_grams=55.0),
]


def _seed_machines() -> None:
    from app.models import Machine
    seeds = [make_machine(**spec) for spec in DEFAULT_MACHINES]
    with Session(_engine) as s:
        for m in seeds:
            if not s.get(Machine, m.id):
                s.add(m)
        s.commit()


def get_engine():
    return _engine


@contextmanager
def session_scope() -> Iterator[Session]:
    with Session(_engine) as s:
        yield s


def get_session() -> Iterator[Session]:
    with Session(_engine) as s:
        yield s
