# Factory Pulse MVP — Backend


## Setup


```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  
# edit ANTHROPIC_API_KEY when you get to slice 5


```

## Slice 1 — Data pipeline

Open two terminals (both with the venv activated):

**Terminal A — API (starts the MQTT ingestor as a background task):**

```bash
uvicorn app.main:app --reload --port 8000
```

**Terminal B — Simulator:**

```bash
python -m app.ingest.simulator            # normal readings
python -m app.ingest.simulator --anomaly M2  # inject overheating/vibration spikes on M2
```

## Verify rows are landing

```bash
sqlite3 factory_pulse.db "select machine_id, temperature, vibration, timestamp from reading order by id desc limit 10;"
sqlite3 factory_pulse.db "select count(*), machine_id from reading group by machine_id;"
```

You should see ~30 rows/min (3 machines × every 2s).

## Notes

- Topic prefix is namespaced (`factory-pulse-omkumarsolanki/...`) so we don't collide with other people using the public HiveMQ broker.
- DB is a SQLite file at `backend/factory_pulse.db`.
