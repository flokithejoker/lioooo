#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
DATABASE_DIR="$ROOT_DIR/database"
BACKEND_VENV_DIR="$BACKEND_DIR/.venv-py312"

BACKEND_PID_FILE="/tmp/lio_challenge1_backend.pid"
FRONTEND_PID_FILE="/tmp/lio_challenge1_frontend.pid"
BACKEND_LOG_FILE="/tmp/lio_challenge1_backend.log"
FRONTEND_LOG_FILE="/tmp/lio_challenge1_frontend.log"
BACKEND_URL="http://127.0.0.1:8000/health"
FRONTEND_URL="http://127.0.0.1:3000"

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1"
    exit 1
  fi
}

port_listener_pids() {
  local port="$1"
  lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true
}

wait_for_http() {
  local url="$1"
  local label="$2"
  local attempts=15
  local delay=1

  require_command curl

  while [ "$attempts" -gt 0 ]; do
    if curl -fsS "$url" >/dev/null 2>&1; then
      return 0
    fi
    attempts=$((attempts - 1))
    sleep "$delay"
  done

  echo "$label failed health check at $url"
  return 1
}

resolve_backend_python() {
  if command -v python3.12 >/dev/null 2>&1; then
    command -v python3.12
    return 0
  fi

  echo "Missing required command: python3.12"
  echo "The backend is pinned to Python 3.12 in backend/pyproject.toml."
  exit 1
}

is_running() {
  local pid_file="$1"
  if [ ! -f "$pid_file" ]; then
    return 1
  fi

  local pid
  pid="$(cat "$pid_file")"
  kill -0 "$pid" >/dev/null 2>&1
}

stop_process() {
  local name="$1"
  local pid_file="$2"

  if [ ! -f "$pid_file" ]; then
    return 0
  fi

  local pid
  pid="$(cat "$pid_file")"

  if kill -0 "$pid" >/dev/null 2>&1; then
    kill "$pid" >/dev/null 2>&1 || true
    sleep 1
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill -9 "$pid" >/dev/null 2>&1 || true
    fi
    echo "$name stopped"
  fi

  rm -f "$pid_file"
}

stop_port_listeners() {
  local name="$1"
  local port="$2"
  local pids

  pids="$(port_listener_pids "$port")"
  if [ -z "$pids" ]; then
    return 0
  fi

  kill $pids >/dev/null 2>&1 || true
  sleep 1

  pids="$(port_listener_pids "$port")"
  if [ -n "$pids" ]; then
    kill -9 $pids >/dev/null 2>&1 || true
  fi

  echo "$name port $port cleared"
}

ensure_backend() {
  local backend_python
  backend_python="$(resolve_backend_python)"

  if [ ! -d "$BACKEND_VENV_DIR" ]; then
    "$backend_python" -m venv "$BACKEND_VENV_DIR"
  fi

  if ! "$BACKEND_VENV_DIR/bin/pip" show procurement-backend >/dev/null 2>&1; then
    "$BACKEND_VENV_DIR/bin/pip" install -e "$BACKEND_DIR"
  fi
}

ensure_frontend() {
  require_command npm

  if [ ! -x "$FRONTEND_DIR/node_modules/.bin/vite" ]; then
    npm install --prefix "$FRONTEND_DIR"
  fi
}

ensure_database() {
  mkdir -p "$DATABASE_DIR"

  (
    cd "$BACKEND_DIR"
    "$BACKEND_VENV_DIR/bin/python" -c "from services.requests import init_database; init_database()"
  )
}

start_backend() {
  if is_running "$BACKEND_PID_FILE"; then
    echo "Backend already running"
    return 0
  fi

  stop_port_listeners "Backend" 8000

  (
    cd "$BACKEND_DIR"
    nohup "$BACKEND_VENV_DIR/bin/python" -m uvicorn main:app --host 127.0.0.1 --port 8000 \
      >"$BACKEND_LOG_FILE" 2>&1 &
    echo $! >"$BACKEND_PID_FILE"
  )
  if ! wait_for_http "$BACKEND_URL" "Backend"; then
    echo "Backend failed to start. Check $BACKEND_LOG_FILE"
    stop_process "Backend" "$BACKEND_PID_FILE"
    exit 1
  fi

  if ! is_running "$BACKEND_PID_FILE"; then
    echo "Backend exited unexpectedly. Check $BACKEND_LOG_FILE"
    rm -f "$BACKEND_PID_FILE"
    exit 1
  fi

  echo "Backend started on http://127.0.0.1:8000"
}

start_frontend() {
  if is_running "$FRONTEND_PID_FILE"; then
    echo "Frontend already running"
    return 0
  fi

  stop_port_listeners "Frontend" 3000

  (
    cd "$FRONTEND_DIR"
    nohup npm run dev -- --host 127.0.0.1 --port 3000 >"$FRONTEND_LOG_FILE" 2>&1 &
    echo $! >"$FRONTEND_PID_FILE"
  )
  if ! wait_for_http "$FRONTEND_URL" "Frontend"; then
    echo "Frontend failed to start. Check $FRONTEND_LOG_FILE"
    stop_process "Frontend" "$FRONTEND_PID_FILE"
    exit 1
  fi

  if ! is_running "$FRONTEND_PID_FILE"; then
    echo "Frontend exited unexpectedly. Check $FRONTEND_LOG_FILE"
    rm -f "$FRONTEND_PID_FILE"
    exit 1
  fi

  echo "Frontend started on http://127.0.0.1:3000"
}

start_all() {
  ensure_backend
  ensure_database
  ensure_frontend
  start_backend
  start_frontend
  echo "Logs:"
  echo "  Backend:  $BACKEND_LOG_FILE"
  echo "  Frontend: $FRONTEND_LOG_FILE"
}

quit_all() {
  stop_process "Frontend" "$FRONTEND_PID_FILE"
  stop_process "Backend" "$BACKEND_PID_FILE"
  stop_port_listeners "Frontend" 3000
  stop_port_listeners "Backend" 8000
}

restart_all() {
  quit_all
  start_all
}

case "${1:-}" in
  start)
    start_all
    ;;
  restart)
    restart_all
    ;;
  quit)
    quit_all
    ;;
  *)
    echo "Usage: ./dev.sh {start|restart|quit}"
    exit 1
    ;;
esac
