import os
import re
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("STUDENT_REG_DB", str(Path(tempfile.gettempdir()) / "student_registration_test.db"))

from app.auth import clear_sessions
from app.database import get_connection, init_db
from app.main import app


@pytest.fixture()
def client(tmp_path):
    os.environ["STUDENT_REG_DB"] = str(tmp_path / "test.db")
    init_db(reset=True)
    clear_sessions()
    with TestClient(app) as test_client:
        yield test_client


def login(client: TestClient, username: str, password: str = "password123"):
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=False)


def create_session_as_lecturer(client: TestClient, course_id: int = 1, topic: str = "Automated test lecture"):
    response = login(client, "lecturer1")
    assert response.status_code == 303
    response = client.post(
        "/lecturer/sessions/create",
        data={
            "course_id": course_id,
            "topic": topic,
            "room": "Test room",
            "session_date": "2026-05-15",
            "start_time": "09:00",
            "end_time": "10:30",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    session_id = int(response.headers["location"].rstrip("/").split("/")[-1])
    with get_connection() as connection:
        row = connection.execute("SELECT * FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()
    assert row is not None
    return session_id, row["token"]


def test_login_for_demo_user(client):
    response = login(client, "student1")
    assert response.status_code == 303
    assert response.headers["location"] == "/student/dashboard"
    assert "srs_session" in response.headers.get("set-cookie", "")


def test_lecturer_can_create_lecture_session(client):
    session_id, token = create_session_as_lecturer(client)
    assert session_id > 0
    assert len(token) > 10


def test_qr_and_registration_link_are_generated(client):
    session_id, token = create_session_as_lecturer(client)
    response = client.get(f"/lecturer/session/{session_id}")
    text = response.text
    assert response.status_code == 200
    assert "data:image/png;base64" in text
    assert f"/a/{token}" in text
    assert "Registration link" in text


def test_student_attendance_registration(client):
    _, token = create_session_as_lecturer(client)
    client.get("/logout")
    assert login(client, "student1").status_code == 303
    response = client.get(f"/a/{token}")
    assert response.status_code == 200
    assert "Attendance registered" in response.text
    with get_connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM attendance_records").fetchone()[0]
    assert count == 1


def test_duplicate_attendance_is_prevented(client):
    _, token = create_session_as_lecturer(client)
    client.get("/logout")
    assert login(client, "student1").status_code == 303
    first = client.get(f"/a/{token}")
    second = client.get(f"/a/{token}")
    assert first.status_code == 200
    assert second.status_code == 409
    assert "Duplicate registration prevented" in second.text
    with get_connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM attendance_records").fetchone()[0]
    assert count == 1


def test_enrolment_check_blocks_not_enrolled_student(client):
    _, token = create_session_as_lecturer(client, course_id=2, topic="Database test lecture")
    client.get("/logout")
    assert login(client, "student1").status_code == 303
    response = client.get(f"/a/{token}")
    assert response.status_code == 409
    assert "Not enrolled" in response.text
    with get_connection() as connection:
        count = connection.execute("SELECT COUNT(*) FROM attendance_records").fetchone()[0]
    assert count == 0


def test_student_attendance_history_page(client):
    _, token = create_session_as_lecturer(client, topic="History test lecture")
    client.get("/logout")
    assert login(client, "student1").status_code == 303
    client.get(f"/a/{token}")
    response = client.get("/student/dashboard")
    assert response.status_code == 200
    assert "History test lecture" in response.text
    assert "SE101" in response.text


def test_lecturer_report_page(client):
    _, token = create_session_as_lecturer(client, topic="Report test lecture")
    client.get("/logout")
    assert login(client, "student1").status_code == 303
    client.get(f"/a/{token}")
    client.get("/logout")
    assert login(client, "lecturer1").status_code == 303
    response = client.get("/lecturer/report")
    assert response.status_code == 200
    assert "Report test lecture" in response.text
    assert "Alice Student" in response.text


def test_admin_overview_page(client):
    assert login(client, "admin1").status_code == 303
    response = client.get("/admin/overview")
    assert response.status_code == 200
    assert "Users" in response.text
    assert "Courses" in response.text
    assert "Alice Student" in response.text
    assert "Software Engineering" in response.text


def test_student_dashboard_has_scan_button_and_active_sessions(client):
    session_id, token = create_session_as_lecturer(client, course_id=2, topic="Active database lecture")
    client.get("/logout")
    assert login(client, "student2").status_code == 303
    response = client.get("/student/dashboard")
    assert response.status_code == 200
    assert "Scan QR / enter code" in response.text
    assert "Active lecture sessions" in response.text
    assert "Active database lecture" in response.text
    assert f"/a/{token}" in response.text


def test_student_scan_page_and_manual_registration_form(client):
    _, token = create_session_as_lecturer(client, course_id=2, topic="Manual token lecture")
    client.get("/logout")
    assert login(client, "student2").status_code == 303
    scan_page = client.get("/student/scan")
    assert scan_page.status_code == 200
    assert "Scan attendance QR code" in scan_page.text
    response = client.post(
        "/student/register-token",
        data={"attendance_link_or_code": f"http://127.0.0.1:8000/a/{token}"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/a/{token}"
    registered = client.get(response.headers["location"])
    assert registered.status_code == 200
    assert "Attendance registered" in registered.text


def test_lecturer_can_close_session_and_block_registration(client):
    session_id, token = create_session_as_lecturer(client, course_id=2, topic="Close session lecture")
    close_response = client.post(f"/lecturer/session/{session_id}/close", follow_redirects=False)
    assert close_response.status_code == 303
    with get_connection() as connection:
        active = connection.execute("SELECT active FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()[0]
    assert active == 0
    client.get("/logout")
    assert login(client, "student2").status_code == 303
    response = client.get(f"/a/{token}")
    assert response.status_code == 409
    assert "Session closed" in response.text
