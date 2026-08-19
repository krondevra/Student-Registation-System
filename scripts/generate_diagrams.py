import shutil
import subprocess
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
PUML_DIR = PROJECT_DIR / "puml"
DIAGRAM_DIR = PROJECT_DIR / "diagrams"


def main() -> int:
    DIAGRAM_DIR.mkdir(exist_ok=True)
    plantuml = shutil.which("plantuml")
    if not plantuml:
        readme = DIAGRAM_DIR / "README.txt"
        readme.write_text(
            "PlantUML executable was not found. The visual model is provided as .puml files in the puml directory.\n"
            "Install PlantUML and run: plantuml -tpng puml/*.puml -o ../diagrams\n",
            encoding="utf-8",
        )
        print("PlantUML executable was not found; .puml files were prepared but PNG diagrams were not generated.")
        return 0

    result = subprocess.run([plantuml, "-tpng", *[str(path) for path in sorted(PUML_DIR.glob("*.puml"))], "-o", str(DIAGRAM_DIR)], cwd=PROJECT_DIR)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
