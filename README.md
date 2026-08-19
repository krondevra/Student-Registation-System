# Student Registration System

A Python/FastAPI web prototype for a Software Engineering / Individual Project 3 course project. The system demonstrates lecture attendance registration with QR codes and role-based access.

## Implemented functionality

- Login system with student, lecturer, and administrator roles.
- Automatically created demo accounts.
- Lecturer dashboard.
- Lecture session creation with start and end time.
- QR code and registration link generation.
- Student attendance registration through QR/link.
- Student QR scanner page with manual link/token fallback.
- Active lecture sessions displayed on the student dashboard.
- Lecturer session closing to stop further registrations.
- Enrolment check before attendance registration.
- Duplicate attendance prevention.
- Student attendance history.
- Lecturer attendance report.
- Administrator users/courses overview page.
- SQLite database storage.
- Clean browser UI for demonstration.
- PlantUML visual model files.
- Automated tests and metrics scripts.

## Demo accounts

| Role | Username | Password |
|---|---|---|
| Student | `student1` | `password123` |
| Student | `student2` | `password123` |
| Lecturer | `lecturer1` | `password123` |
| Administrator | `admin1` | `password123` |

Demo enrolments:

- `student1` is enrolled in `SE101 - Software Engineering`.
- `student2` is enrolled in `SE101 - Software Engineering` and `DB201 - Database Design`.

## Local run

```bash
cd Student_registration_system
chmod +x setup.sh
./setup.sh
```

Open:

```text
http://127.0.0.1:8000
```

## LAN run for access from another device

Use this when the lecturer runs the server on a laptop and a student opens the system from another device on the same Wi-Fi/network.

```bash
cd Student_registration_system
chmod +x run_lan.sh
./run_lan.sh
```

The script prints a LAN URL similar to:

```text
http://192.168.1.25:8000
```

Open that URL on the student's device. The lecturer should also open the application through the LAN URL when showing or copying QR links. Otherwise, a QR code generated from `127.0.0.1` or `localhost` will point back to the student's own device instead of the lecturer's laptop.

If automatic IP detection is wrong, set the public URL manually:

```bash
PUBLIC_BASE_URL=http://YOUR_LAPTOP_IP:8000 ./run_lan.sh
```

If another device cannot open the URL, check that both devices are on the same network and that the laptop firewall allows incoming connections to port `8000`.

## Student QR scanning note

The student dashboard has a **Scan QR / enter code** button. It opens a page that attempts camera QR scanning through the browser. Some browsers block camera access on plain `http://192.168...` addresses. The page also includes a manual form where a student can paste the registration link or token, and the student dashboard displays active sessions for the student's enrolled courses.

## Automated checks

Run all available checks:

```bash
cd Student_registration_system
chmod +x check_project.sh
./check_project.sh
```

The script runs:

- `scripts/calculate_metrics.py`
- `scripts/run_tests.py`
- `scripts/full_system_check.py`

Generated result files:

- `tests/test_results.txt`
- `tests/full_system_check.txt`
- `tests/metrics.txt`
- `tests/metrics.json`

## Individual test commands

Run pytest tests only:

```bash
source venv/bin/activate
python scripts/run_tests.py
```

Run the full system check only:

```bash
source venv/bin/activate
python scripts/full_system_check.py
```

Run metrics only:

```bash
source venv/bin/activate
python scripts/calculate_metrics.py
```

## Visual model

PlantUML source files are located in `puml/`.

To generate PNG diagrams locally, install PlantUML and run:

```bash
python scripts/generate_diagrams.py
```

If PlantUML is not installed, the `.puml` files remain usable as the visual model source files.

## Project structure

```text
Student_registration_system/
├── setup.sh
├── run_lan.sh
├── check_project.sh
├── README.md
├── app/
├── frontend/
├── puml/
├── diagrams/
├── screenshots/
├── scripts/
└── tests/
```
