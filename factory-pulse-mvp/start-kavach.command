#!/usr/bin/env bash
# Kavach — one-shot dev bootstrap.
# Double-click this file in Finder, or run it from Terminal.
# Boots: FastAPI (port 8000), MQTT simulator with --anomaly M2, Next.js (port 3000).
# Stop everything with ./stop-kavach.command

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$ROOT/.run"
PID_FILE="$LOG_DIR/pids"

mkdir -p "$LOG_DIR"

echo ""
echo "Kavach dev boot"
echo "==============="
echo "Workspace: $ROOT"
echo "Logs:      $LOG_DIR"
echo ""

# --- pre-flight ---
if [[ ! -d "$ROOT/backend/.venv" ]]; then
  echo "[setup] creating Python venv"
  ( cd "$ROOT/backend" && python3 -m venv .venv ) || { echo "venv create failed"; exit 1; }
fi

if [[ ! -f "$ROOT/backend/.venv/bin/uvicorn" ]]; then
  echo "[setup] installing backend deps (one-time)"
  ( cd "$ROOT/backend" && source .venv/bin/activate && pip install -q -r requirements.txt ) \
    || { echo "pip install failed"; exit 1; }
fi

if [[ ! -d "$ROOT/frontend/node_modules" ]]; then
  echo "[setup] installing frontend deps (one-time, may take a minute)"
  ( cd "$ROOT/frontend" && npm install --silent ) || { echo "npm install failed"; exit 1; }
fi

# --- clean up anything still running from a previous boot ---
if [[ -f "$PID_FILE" ]]; then
  while read -r pid name; do
    if kill -0 "$pid" 2>/dev/null; then
      echo "[cleanup] stopping previous $name (pid $pid)"
      kill "$pid" 2>/dev/null || true
    fi
  done < "$PID_FILE"
  rm -f "$PID_FILE"
fi
# also free 8000 / 3000 just in case
lsof -ti:8000 2>/dev/null | xargs -r kill -9 2>/dev/null || true
lsof -ti:3000 2>/dev/null | xargs -r kill -9 2>/dev/null || true

# --- start backend ---
echo "[boot] FastAPI on :8000"
(
  cd "$ROOT/backend"
  source .venv/bin/activate
  exec uvicorn app.main:app --port 8000 --reload \
    > "$LOG_DIR/backend.log" 2>&1
) &
BACKEND_PID=$!
echo "$BACKEND_PID backend" >> "$PID_FILE"

# wait for /health
for i in {1..30}; do
  if curl -s --max-time 1 http://127.0.0.1:8000/health >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

# --- start simulator with anomaly profile on M2 ---
echo "[boot] simulator (anomaly-pressure M2 — pump degradation profile)"
(
  cd "$ROOT/backend"
  source .venv/bin/activate
  exec python -m app.ingest.simulator --anomaly-pressure M2 \
    > "$LOG_DIR/simulator.log" 2>&1
) &
SIM_PID=$!
echo "$SIM_PID simulator" >> "$PID_FILE"

# --- start frontend ---
echo "[boot] Next.js on :3000"
(
  cd "$ROOT/frontend"
  exec npm run dev \
    > "$LOG_DIR/frontend.log" 2>&1
) &
FRONT_PID=$!
echo "$FRONT_PID frontend" >> "$PID_FILE"

# wait for next.js to start serving
for i in {1..40}; do
  if curl -s --max-time 1 http://127.0.0.1:3000 >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

echo ""
echo "READY"
echo "  Dashboard:  http://localhost:3000"
echo "  API health: http://localhost:8000/health"
echo "  Logs:       tail -f $LOG_DIR/{backend,simulator,frontend}.log"
echo "  Stop:       $ROOT/stop-kavach.command"
echo ""
echo "Pump-risk detector needs ~80s of telemetry before the gauge populates."
echo "The simulator's M2 anomaly profile injects a slow pressure climb — you"
echo "should see the gauge cross HIGH within ~2 minutes after that."
echo ""

# open the dashboard in the default browser
open http://localhost:3000 2>/dev/null || true

# keep the script window open so the user can watch
echo "Tailing combined logs (Ctrl+C to detach — servers keep running):"
echo ""
tail -f "$LOG_DIR/backend.log" "$LOG_DIR/simulator.log" "$LOG_DIR/frontend.log"
