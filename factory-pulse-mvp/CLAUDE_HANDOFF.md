# Kavach / Factory Pulse — handoff to terminal Claude

**You are picking up an in-progress Sprint 1 demo.** A Cowork-mode Claude
session (the one that wrote this file) built an ML pump-degradation detector
and a Sprint-1 UI card. Your job in this terminal: boot the stack, watch
telemetry flow, and confirm the dashboard shows the alert path firing.

Do NOT rewrite the architecture. Read this brief first, then execute.

---

## What Sprint 1 is solving

Detect hydraulic pump seal/bearing degradation on Haitian injection-molding
presses **24–72h before** the pump seizes. Owner gets a Gujarati WhatsApp
alert ("replace seal kit"); the dashboard shows pump-health for each press.

Business impact per catch: ~₹3,00,000 (₹1.5L pump + 2–3 days lost production)
prevented by a ~₹3,500 seal-kit replacement.

---

## What's wired (verified syntax-clean, calibration-tested)

**Backend** (`backend/app`):

- `ml/degradation.py` — NEW. Per-machine EWMA baseline + rolling
  linear-regression slope. Emits `PumpRisk{baseline_bar, current_avg_bar,
  slope_bar_per_min, drift_pct, duration_above_baseline, risk_score 0..1,
  severity}`. Needs ≥40 readings (80 s at 2 s cadence) before scoring.
  Calibrated so:
    - flat noisy signal → risk ~0.32 (nominal)
    - 0.10 bar/min drift → crosses HIGH in ~54 s
    - 0.40 bar/min drift → crosses HIGH in ~26 s
- `ml/rules.py` — `check_rules()` returns `(alerts, pump_risk)`. Fires a new
  `hydraulic_pump_risk` rule when severity is high/critical. The original
  `hydraulic_pressure_trend` 4 %-baseline rule is kept as a precision
  guardrail.
- `ml/rule_profiles.py` — `hydraulic_pump_risk` profile added (TTF 48 h,
  ₹3,00,000 estimated savings, Gujarati/Hindi/English action).
- `ingest/mqtt_client.py` — broadcasts `pump_risk` snapshot on every reading
  once warmed up.

**Frontend** (`frontend/src`):

- `lib/types.ts` — `PumpRisk` type, `LiveEvent.pump_risk?` added.
- `store/useStore.ts` — `pumpRisk: Record<machine_id, PumpRisk>` slice.
- `components/PumpHealthCard.tsx` — NEW. Sprint 1 hero card. Half-donut
  risk gauge + hydraulic now / EWMA baseline / drift % / slope bar·min⁻¹ /
  duration % / safe max + 60-cycle sparkline + (when a rule fires) Gujarati
  action panel with TTF and ₹ at risk.
- `components/OpsView.tsx` — slotted a "Sprint 1 · Hydraulic pump
  degradation" section between SavingsHero and the existing Production
  units grid, rendering one PumpHealthCard per machine.

**Bootstrap**:

- `start-kavach.command` — one-shot dev launcher (backend + simulator with
  `--anomaly-pressure M2` + Next.js).
- `stop-kavach.command` — kills all three and frees ports 8000/3000.

---

## Boot it

```bash
cd ~/WorkSpace/hardware-startup/factory-pulse-mvp
./start-kavach.command
```

That script does the right thing — handles venv/node_modules setup, kills any
stale processes on 8000/3000, waits on `/health` and `:3000`, then opens
`http://localhost:3000` in your browser and tails the combined logs.

If you'd rather run components by hand (e.g. to iterate on one piece):

```bash
# Terminal A — API + MQTT ingestor
cd backend && source .venv/bin/activate
uvicorn app.main:app --port 8000 --reload

# Terminal B — telemetry simulator with the M2 pump-degradation profile
cd backend && source .venv/bin/activate
python -m app.ingest.simulator --anomaly-pressure M2

# Terminal C — dashboard
cd frontend && npm run dev
```

The simulator publishes one reading per machine every 2 s. The M2 anomaly
mode adds a slow upward drift (~0.10 bar / 2 s cycle ≈ 3 bar/min) to its
hydraulic pressure.

---

## What to look for (your verification steps)

**1. Telemetry is landing**

```bash
cd backend
sqlite3 kavach.db "select machine_id, count(*) from reading
                   where timestamp > datetime('now','-2 minutes') group by 1;"
```

Expect M1, M2, M3 each with ~60 rows in a 2-minute window.

**2. The ML detector is producing scores**

```bash
tail -f .run/backend.log | grep -i pump
```

Once warmed up, `mqtt_client` will log anomalies when M2's risk crosses high:
`ANOMALY M2 [high] ₹3,00,000: Pump risk score 0.7X — baseline ... slope +X.XX bar/min ...`

**3. The dashboard is rendering**

Open `http://localhost:3000`, switch to **Ops view** (the operator dashboard,
not Owner). Look for the new section **"Sprint 1 · Hydraulic pump
degradation"** with three cards (M1, M2, M3). Within ~80 s the risk gauge
populates. Within ~3 min, **M2's gauge should cross into HIGH or CRITICAL**,
the card border turns red-tinted, and the action panel renders with the
Gujarati seal-kit message and "₹ AT RISK ₹3,00,000".

**4. WebSocket is broadcasting risk on every tick**

In Chrome devtools → Network → WS → `/ws/live` → Messages. Each message is
a `type:"reading"` event; once warmed up it includes a `pump_risk` object.

**5. WhatsApp leg (optional)**

Twilio credentials aren't required — `alerts/composer.py` will log the
composed Gujarati string and skip the network call when env vars are unset.
That's intentional for the demo. To send for real:

```bash
# in backend/.env
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886   # sandbox number
ALERT_WHATSAPP_TO=whatsapp:+91XXXXXXXXXX     # your sandbox-joined phone
```

---

## If something's wrong

| Symptom                                | Likely cause                                       | Fix                                                                   |
|----------------------------------------|----------------------------------------------------|------------------------------------------------------------------------|
| Gauges stuck on "warming up"           | Telemetry isn't reaching the DB                   | Check `.run/simulator.log` for MQTT connect; check `kavach.db` row count |
| Gauge populates but never crosses high | M2 anomaly profile not on, or wrong flag          | Confirm simulator launched with `--anomaly-pressure M2`               |
| Card renders without action panel      | Detector hasn't fired the rule yet                | Wait — first cross happens ~2–3 min after warmup completes            |
| 422 / Pydantic errors on startup       | `.env` missing or stale                            | `cp backend/.env.example backend/.env`                                |
| Backend exits immediately              | Port 8000 already in use                          | `lsof -ti:8000 \| xargs kill -9`                                       |

---

## Don't touch unless asked

- The original `hydraulic_pressure_trend` rule stays in place — don't delete it.
- Owner view (`OwnerView.tsx`) is the customer-facing simplified view; the
  pump-health card lives in **Ops** view only for now.
- The AWS production architecture (IoT Core / Timestream / SageMaker /
  Bedrock) is the *future* path; nothing in that lane is implemented yet.

When you're done, the Cowork session expects a brief: did the rule fire,
how long after the drift started, did the dashboard render the alert panel.
