#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

APP_ROOT=$(pwd)
VENV="$APP_ROOT/.venv"
PID_FILE="$APP_ROOT/logs/app.pid"
LOG_FILE="$APP_ROOT/logs/run.out"

ensure_env() {
  mkdir -p "$APP_ROOT/logs" "$APP_ROOT/session"
  if [ ! -d "$VENV" ]; then
    echo "Virtualenv not found. Run scripts/install.sh first." >&2
    exit 1
  fi
}

is_running() {
  if [ -f "$PID_FILE" ]; then
    local pid
    pid=$(cat "$PID_FILE" || true)
    if [ -n "${pid:-}" ] && ps -p "$pid" > /dev/null 2>&1; then
      return 0
    fi
  fi
  return 1
}

start() {
  ensure_env
  if is_running; then
    echo "Already running with PID $(cat "$PID_FILE")."; exit 0
  fi
  # Activate venv and start python directly to capture Python PID
  # shellcheck disable=SC1091
  source "$VENV/bin/activate"
  nohup python -u -m src.main > "$LOG_FILE" 2>&1 &
  echo $! > "$PID_FILE"
  echo "Started. PID=$(cat "$PID_FILE"), logs: $LOG_FILE"
}

stop() {
  if ! is_running; then
    echo "Not running."; exit 0
  fi
  local pid
  pid=$(cat "$PID_FILE")
  echo "Stopping PID $pid ..."
  kill "$pid" 2>/dev/null || true
  for i in {1..20}; do
    if ps -p "$pid" > /dev/null 2>&1; then
      sleep 0.5
    else
      break
    fi
  done
  if ps -p "$pid" > /dev/null 2>&1; then
    echo "Force killing PID $pid"
    kill -9 "$pid" 2>/dev/null || true
  fi
  rm -f "$PID_FILE"
  echo "Stopped."
}

status() {
  if is_running; then
    local pid
    pid=$(cat "$PID_FILE")
    ps -o pid,etime,command -p "$pid"
  else
    echo "Not running."
  fi
}

logs() {
  ensure_env
  touch "$LOG_FILE"
  tail -f "$LOG_FILE"
}

cleanup_session() {
  # Remove leftover SQLite journal files that may cause database is locked
  local session_name base
  if [ -f .env ]; then
    session_name=$(grep -E '^SESSION_NAME=' .env | head -n1 | cut -d'=' -f2-)
  fi
  session_name=${session_name:-myt_tg}
  base="$APP_ROOT/session/${session_name}.session"
  if is_running; then
    echo "Service is running. Stop it first before cleanup." >&2
    exit 1
  fi
  for ext in "" ".wal" ".shm" "-journal" ".session-journal"; do
    f="${base}${ext}"
    if [ -f "$f" ]; then
      rm -f "$f"
      echo "Removed: $f"
    fi
  done
}

case "${1:-}" in
  start) start ;;
  stop) stop ;;
  status) status ;;
  logs) logs ;;
  cleanup-session) cleanup_session ;;
  *) echo "Usage: $0 {start|stop|status|logs|cleanup-session}"; exit 1 ;;
 esac 