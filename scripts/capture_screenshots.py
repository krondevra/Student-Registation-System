import re
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))
SCREENSHOT_DIR = PROJECT_DIR / "screenshots"
CSS_PATH = PROJECT_DIR / "frontend" / "static" / "styles.css"


def html_to_png(html: str, output_path: Path) -> None:
    from weasyprint import HTML
    import fitz

    css = CSS_PATH.read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/static/styles.css">', f"<style>{css}</style>")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as pdf_file:
        pdf_path = Path(pdf_file.name)
    HTML(string=html, base_url=str(PROJECT_DIR)).write_pdf(str(pdf_path))
    document = fitz.open(str(pdf_path))
    page = document[0]
    pixmap = page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
    pixmap.save(str(output_path))
    document.close()
    pdf_path.unlink(missing_ok=True)


def save_response(response, filename: str) -> None:
    if response.status_code >= 400:
        raise RuntimeError(f"Cannot capture {filename}: HTTP {response.status_code}")
    html_to_png(response.text, SCREENSHOT_DIR / filename)


def main() -> int:
    from fastapi.testclient import TestClient
    from app.auth import clear_sessions
    from app.database import init_db
    from app.main import app

    SCREENSHOT_DIR.mkdir(exist_ok=True)
    init_db(reset=True)
    clear_sessions()

    with TestClient(app) as client:
        save_response(client.get("/login"), "01_login.png")

        lecturer_dashboard = client.post(
            "/login",
            data={"username": "lecturer1", "password": "password123"},
            follow_redirects=True,
        )
        save_response(lecturer_dashboard, "02_lecturer_dashboard.png")

        session_page = client.post(
            "/lecturer/sessions/create",
            data={
                "course_id": 1,
                "topic": "Demonstration lecture",
                "room": "Auditorium 305",
                "session_date": "2026-05-15",
                "start_time": "09:00",
                "end_time": "10:30",
            },
            follow_redirects=True,
        )
        save_response(session_page, "03_session_qr.png")
        match = re.search(r'href="(?:http://testserver)?(/a/[^"]+)"', session_page.text)
        if not match:
            match = re.search(r'href="http://testserver(/a/[^"]+)"', session_page.text)
        if not match:
            raise RuntimeError("Registration link was not found in session page HTML")
        attendance_path = match.group(1)

        client.get("/logout")
        student_dashboard = client.post(
            "/login",
            data={"username": "student1", "password": "password123"},
            follow_redirects=True,
        )
        save_response(student_dashboard, "04_student_dashboard_before.png")

        attendance_result = client.get(attendance_path)
        save_response(attendance_result, "05_attendance_result.png")

        client.get("/logout")
        client.post("/login", data={"username": "lecturer1", "password": "password123"}, follow_redirects=True)
        save_response(client.get("/lecturer/report"), "06_lecturer_report.png")

        client.get("/logout")
        admin_overview = client.post(
            "/login",
            data={"username": "admin1", "password": "password123"},
            follow_redirects=True,
        )
        save_response(admin_overview, "07_admin_overview.png")

    print(f"Screenshots saved to {SCREENSHOT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
