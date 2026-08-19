#!/usr/bin/env bash
set -e

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_DIR="$BASE_DIR/app"
VENV_DIR="$BASE_DIR/venv"
HOST="${HOST:-127.0.0.1}"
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

mkdir -p "$BASE_DIR/frontend/templates" "$BASE_DIR/frontend/static" "$BASE_DIR/puml" "$BASE_DIR/diagrams" "$BASE_DIR/screenshots" "$BASE_DIR/scripts" "$BASE_DIR/tests"
touch "$APP_DIR/__init__.py"

prepare_venv
source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$APP_DIR/requirements.txt"

python - <<'PY'
from app.database import init_db, get_db_path
init_db(reset=False)
print(f"SQLite database is ready: {get_db_path()}")
PY

python "$BASE_DIR/scripts/generate_diagrams.py"
python "$BASE_DIR/scripts/calculate_metrics.py"
python "$BASE_DIR/scripts/run_tests.py"

cat <<EOF2

Student Registration System is ready.
Demo URL: http://127.0.0.1:$PORT
Demo accounts:
  student1 / password123
  student2 / password123
  lecturer1 / password123
  admin1 / password123

The local server is starting now. Press Ctrl+C to stop it.
EOF2

cd "$BASE_DIR"
python -m uvicorn app.main:app --host "$HOST" --port "$PORT" --reload
