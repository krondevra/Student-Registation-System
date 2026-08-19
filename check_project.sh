#!/usr/bin/env bash
set -e

BASE_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$BASE_DIR/venv"

if [ ! -d "$VENV_DIR" ]; then
  python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"
python -m pip install --upgrade pip
python -m pip install -r "$BASE_DIR/app/requirements.txt"

python "$BASE_DIR/scripts/calculate_metrics.py"
python "$BASE_DIR/scripts/run_tests.py"
python "$BASE_DIR/scripts/full_system_check.py"

echo
echo "All available automated checks finished."
echo "Pytest results: $BASE_DIR/tests/test_results.txt"
echo "Full system check results: $BASE_DIR/tests/full_system_check.txt"
echo "Metrics: $BASE_DIR/tests/metrics.txt"
