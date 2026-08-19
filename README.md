# Student Registration System

This is a working Python web prototype for a Software Engineering / Individual Project 3 course project. The system demonstrates lecture attendance registration through QR codes or direct registration links.

## Implemented functionality

- Login system with roles: student, lecturer, administrator.
- Demo accounts created automatically during database initialization.
- Lecturer dashboard.
- Lecture session creation.
- QR code and registration link generation.
- Student attendance registration through QR/link.
- Enrolment check before attendance registration.
- Duplicate attendance prevention.
- Student attendance history.
- Lecturer attendance report.
- Administrator overview for users, courses, enrolments, and sessions.
- SQLite database storage.
- Clean browser UI suitable for demonstration.
- Automated tests and saved test results.
- Metrics script for class and system metrics useful for Chidamber and Kemerer analysis.
- PlantUML visual model files.

## Demo accounts

| Role | Username | Password |
|---|---|---|
| Student | student1 | password123 |
| Student | student2 | password123 |
| Lecturer | lecturer1 | password123 |
| Administrator | admin1 | password123 |

## Quick start

```bash
cd Student_registration_system
chmod +x setup.sh
./setup.sh
```

Open the printed local URL:

```text
http://127.0.0.1:8000
```

## Manual commands

Create or refresh the database:

```bash
python -c "from app.database import init_db; init_db(reset=True)"
```

Run the server:

```bash
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Run tests and save results:

```bash
python scripts/run_tests.py
```

Calculate metrics:

```bash
python scripts/calculate_metrics.py
```

Generate PlantUML diagrams if PlantUML is installed:

```bash
python scripts/generate_diagrams.py
```

Capture browser screenshots if Playwright and Chromium are available:

```bash
python scripts/capture_screenshots.py
```

## Main files

- `app/main.py` — FastAPI routes and page controllers.
- `app/database.py` — SQLite schema, initialization, and demo data.
- `app/models.py` — domain classes.
- `app/repositories.py` — database access layer.
- `app/services.py` — business logic layer.
- `app/auth.py` — simple session handling.
- `app/qr_service.py` — QR code generation.
- `frontend/templates/` — HTML templates.
- `frontend/static/styles.css` — UI styling.
- `puml/` — PlantUML visual model.
- `scripts/run_tests.py` — automated test runner.
- `scripts/calculate_metrics.py` — metrics extraction script.
- `scripts/capture_screenshots.py` — screenshot capture script.
