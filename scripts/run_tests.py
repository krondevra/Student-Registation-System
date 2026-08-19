import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
RESULT_FILE = PROJECT_DIR / "tests" / "test_results.txt"


def main() -> int:
    command = [sys.executable, "-m", "pytest", "-q", str(PROJECT_DIR / "tests")]
    result = subprocess.run(command, cwd=PROJECT_DIR, text=True, capture_output=True)
    output = "$ " + " ".join(command) + "\n\n" + result.stdout
    if result.stderr:
        output += "\nSTDERR:\n" + result.stderr
    output += f"\nExit code: {result.returncode}\n"
    RESULT_FILE.write_text(output, encoding="utf-8")
    print(output)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
