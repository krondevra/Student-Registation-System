#!/usr/bin/env bash
set -e

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$BASE_DIR/app"
VENV_DIR="$BASE_DIR/.venv"
PORT="${PORT:-8000}"

prepare_venv() {
  if [ -d "$VENV_DIR" ] && [ ! -f "$VENV_DIR/bin/activate" ]; then
    echo "Existing virtual environment is incomplete. Recreating: $VENV_DIR"
    rm -rf "$VENV_DIR"
  fi

  if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
  fi

  if [ ! -f "$VENV_DIR/bin/activate" ]; then
    echo "Error: virtual environment was not created correctly: $VENV_DIR" >&2
    exit 1
  fi
}

get_lan_ip() {
  local ip=""
  if command -v hostname >/dev/null 2>&1; then
    ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  fi
  if [ -z "$ip" ] && command -v ip >/dev/null 2>&1; then
    ip="$(ip route get 1.1.1.1 2>/dev/null | awk '{for (i=1;i<=NF;i++) if ($i=="src") {print $(i+1); exit}}')"
  fi
  if [ -z "$ip" ]; then
    ip="127.0.0.1"
  fi
  echo "$ip"
}

prepare_venv
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$APP_DIR/requirements.txt"

python - <<'PY'
from app.database import init_db, get_db_path
init_db(reset=False)
print(f"SQLite database is ready: {get_db_path()}")
PY

LAN_IP="$(get_lan_ip)"
export PUBLIC_BASE_URL="http://$LAN_IP:$PORT"

cat <<EOF2

Student Registration System LAN mode is starting.
Local URL:  http://127.0.0.1:$PORT
LAN URL:    http://$LAN_IP:$PORT
QR base URL: http://$LAN_IP:$PORT

Use the LAN URL from another device on the same Wi-Fi/network.
Press Ctrl+C to stop the server.
EOF2

cd "$BASE_DIR"
python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT"
