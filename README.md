# Student-Registration-System

Student-Registration-System is a QR-code lecture attendance web app built with FastAPI, SQLite, and a Jinja2 frontend. Lecturers open lecture sessions and show a generated QR code; students scan it to register their attendance, review their history, and lecturers and administrators get attendance reports and system overviews.

## Features

- FastAPI backend with Jinja2 templates and static file serving
- Session-cookie login with student, lecturer, and administrator roles
- SQLite persistence for users, courses, enrollments, lecture sessions, and attendance
- Lecturer dashboard: create lecture sessions, show a QR code, close sessions
- One-tap attendance registration through tokenized QR links (`/a/{token}`)
- Student dashboard with personal attendance history
- Lecturer attendance reports and administrator system overview
- Health check endpoint and security headers middleware
- Test suite (`pytest`) plus a full system check and code metrics scripts

## Project Structure

```text
app/
  main.py            FastAPI app, routes, health check
  auth.py            Session manager and login handling
  models.py          Domain models (users, courses, sessions, attendance)
  database.py        SQLite schema, seeding, and access helpers
  repositories.py    Data access layer
  services.py        Auth, courses, lectures, attendance, reports, admin
  qr_service.py      QR code generation as data URLs
  web_common.py      Security headers and health payload
frontend/
  templates/         Login, dashboards, session detail, reports
  static/            Shared styling and behavior
scripts/
  calculate_metrics.py  Code metrics report
tests/
  test_app.py           Pytest suite
  run_tests.py          Test runner
  full_system_check.py  End-to-end system check
```

## Requirements

- Python 3.10+

## Run

One-command setup (creates `.venv`, installs dependencies, initializes the database, runs metrics and tests, then starts the server):

```bash
chmod +x setup.sh
./setup.sh
```

Or serve on your local network:

```bash
./run_lan.sh
```

Open:

- App: `http://127.0.0.1:8000`
- API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

Demo accounts (seeded on first run): `student1`, `student2`, `lecturer1`, `admin1` — all with password `password123`.

## Notes

- `app/student_registration.db` is created automatically at runtime and is intentionally ignored by Git.
- The setup scripts create virtual environments and can start `uvicorn`; this repository history commits the generated project files, not dependency folders.

## License

[MIT License](LICENSE) © 2026 Devids Kronbergs.
