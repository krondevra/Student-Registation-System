"""End-to-end system check for the Student Registration System.

The script uses FastAPI TestClient, a temporary SQLite database, and the real
application routes. It does not require a running web server.
"""

from __future__ import annotations

import os
import tempfile
import sys
from datetime import date
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))
RESULT_FILE = PROJECT_DIR / "tests" / "full_system_check.txt"
TEST_DB = Path(tempfile.gettempdir()) / "student_registration_full_system_check.db"

os.environ["STUDENT_REG_DB"] = str(TEST_DB)
os.environ.setdefault("PUBLIC_BASE_URL", "http://127.0.0.1:8000")

from fastapi.testclient import TestClient  # noqa: E402

from app.auth import clear_sessions  # noqa: E402
from app.database import get_connection, init_db  # noqa: E402
from app.main import app  # noqa: E402


class CheckRunner:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.failures = 0

    def record(self, name: str, ok: bool, details: str = "") -> None:
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {name}"
        if details:
            line += f" - {details}"
        self.lines.append(line)
        print(line)
        if not ok:
            self.failures += 1

    def expect(self, name: str, condition: bool, details: str = "") -> None:
        self.record(name, bool(condition), details)


def login(client: TestClient, username: str, password: str = "password123"):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=False)


def logout(client: TestClient) -> None:
    client.get("/logout", follow_redirects=False)


def main() -> int:
    runner = CheckRunner()
    init_db(reset=True)
    clear_sessions()

    with TestClient(app) as client:
        # 1. Login as lecturer.
        response = login(client, "lecturer1")
        runner.expect("Lecturer login", response.status_code == 303 and response.headers.get("location") == "/lecturer/dashboard", f"status={response.status_code}")

        # 2. Create a Database Design lecture session.
        response = client.post(
            "/lecturer/sessions/create",
            data={
                "course_id": 2,
                "topic": "Full system check lecture",
                "room": "Demo room",
                "session_date": date.today().isoformat(),
                "start_time": "10:00",
                "end_time": "11:30",
            },
            follow_redirects=False,
        )
        created = response.status_code == 303 and response.headers.get("location", "").startswith("/lecturer/session/")
        runner.expect("Lecturer creates active lecture session", created, f"status={response.status_code}")
        if not created:
            RESULT_FILE.write_text("\n".join(runner.lines), encoding="utf-8")
            return 1

        session_id = int(response.headers["location"].rstrip("/").split("/")[-1])
        with get_connection() as connection:
            session = connection.execute("SELECT * FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()
        token = session["token"] if session else ""
        runner.expect("Session stored in SQLite", session is not None and bool(token), f"session_id={session_id}")

        # 3. QR and registration link generation.
        response = client.get(f"/lecturer/session/{session_id}")
        qr_ok = response.status_code == 200 and "data:image/png;base64" in response.text and f"/a/{token}" in response.text
        runner.expect("QR code and registration link generated", qr_ok, f"status={response.status_code}")

        # 4. Student dashboard shows the scan/manual registration path and active sessions.
        logout(client)
        response = login(client, "student2")
        runner.expect("Student2 login", response.status_code == 303 and response.headers.get("location") == "/student/dashboard", f"status={response.status_code}")
        response = client.get("/student/dashboard")
        active_ok = response.status_code == 200 and "Scan QR / enter code" in response.text and "Full system check lecture" in response.text
        runner.expect("Student active sessions and QR scan entry", active_ok, f"status={response.status_code}")
        response = client.get("/student/scan")
        runner.expect("Student QR scan/manual code page", response.status_code == 200 and "Scan attendance QR code" in response.text, f"status={response.status_code}")

        # 5. Enrolled student registers attendance via the manual link parser.
        response = client.post(
            "/student/register-token",
            data={"attendance_link_or_code": f"http://127.0.0.1:8000/a/{token}"},
            follow_redirects=False,
        )
        manual_ok = response.status_code == 303 and response.headers.get("location") == f"/a/{token}"
        runner.expect("Manual registration link redirects to attendance endpoint", manual_ok, f"status={response.status_code}")
        response = client.get(f"/a/{token}")
        runner.expect("Student2 attendance registration", response.status_code == 200 and "Attendance registered" in response.text, f"status={response.status_code}")

        # 5. Duplicate attendance is blocked.
        response = client.get(f"/a/{token}")
        runner.expect("Duplicate attendance prevention", response.status_code == 409 and "Duplicate registration prevented" in response.text, f"status={response.status_code}")

        # 6. Student attendance history shows the registered lecture.
        response = client.get("/student/dashboard")
        history_ok = response.status_code == 200 and "Full system check lecture" in response.text and "DB201" in response.text
        runner.expect("Student attendance history", history_ok, f"status={response.status_code}")

        # 7. Student not enrolled in DB201 is blocked.
        logout(client)
        response = login(client, "student1")
        runner.expect("Student1 login", response.status_code == 303, f"status={response.status_code}")
        response = client.get(f"/a/{token}")
        runner.expect("Enrolment check blocks not enrolled student", response.status_code == 409 and "Not enrolled" in response.text, f"status={response.status_code}")

        # 8. Lecturer report shows registered attendance.
        logout(client)
        response = login(client, "lecturer1")
        runner.expect("Lecturer re-login", response.status_code == 303, f"status={response.status_code}")
        response = client.get("/lecturer/report")
        report_ok = response.status_code == 200 and "Full system check lecture" in response.text and "Bob Student" in response.text
        runner.expect("Lecturer attendance report", report_ok, f"status={response.status_code}")

        # 9. Admin overview opens and shows users/courses.
        logout(client)
        response = login(client, "admin1")
        runner.expect("Admin login", response.status_code == 303 and response.headers.get("location") == "/admin/overview", f"status={response.status_code}")
        response = client.get("/admin/overview")
        admin_ok = response.status_code == 200 and "Users" in response.text and "Courses" in response.text and "Database Design" in response.text
        runner.expect("Admin users/courses overview", admin_ok, f"status={response.status_code}")

        # 10. Lecturer can close the session and the system stores the closed status.
        logout(client)
        response = login(client, "lecturer1")
        runner.expect("Lecturer login before closing session", response.status_code == 303, f"status={response.status_code}")
        response = client.post(f"/lecturer/session/{session_id}/close", follow_redirects=False)
        close_ok = response.status_code == 303 and response.headers.get("location") == f"/lecturer/session/{session_id}"
        runner.expect("Lecturer closes attendance registration", close_ok, f"status={response.status_code}")
        with get_connection() as connection:
            active = connection.execute("SELECT active FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()[0]
        runner.expect("Closed session stored in SQLite", active == 0, f"active={active}")

        # 11. Database contains exactly one attendance record for the checked session.
        with get_connection() as connection:
            count = connection.execute("SELECT COUNT(*) FROM attendance_records WHERE session_id = ?", (session_id,)).fetchone()[0]
        runner.expect("Attendance database count", count == 1, f"count={count}")

    summary = f"\nSummary: {len(runner.lines) - runner.failures} passed, {runner.failures} failed."
    runner.lines.append(summary)
    print(summary)
    RESULT_FILE.write_text("\n".join(runner.lines) + "\n", encoding="utf-8")
    return 0 if runner.failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
