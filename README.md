# Student Registration System

Python/FastAPI web prototype for a student lecture attendance registration system with QR/link attendance registration.

## Demo accounts

- `student1 / password123`
- `student2 / password123`
- `lecturer1 / password123`
- `admin1 / password123`

## Run locally

```bash
cd Student_registration_system
chmod +x setup.sh run_lan.sh check_project.sh
./setup.sh
```

Local URL:

```text
http://127.0.0.1:8000
```

## Run on local network

Use this when a student opens the project from another device on the same Wi-Fi/network:

```bash
cd Student_registration_system
chmod +x setup.sh run_lan.sh check_project.sh
./run_lan.sh
```

The script prints the LAN URL, for example:

```text
http://192.168.0.102:8000
```

## Run checks

```bash
cd Student_registration_system
chmod +x check_project.sh
./check_project.sh
```

The check results are saved in:

- `tests/test_results.txt`
- `tests/full_system_check.txt`
- `tests/metrics.txt`
- `tests/metrics.json`

## Reused generic web components

This project keeps the attendance logic specific to the Student Registration System, but it also reuses/adapts several generic web-project components from an earlier LocalGPT shell-script project:

- readable shell generator workflow with `cat <<EOF` file creation;
- FastAPI static-file application structure;
- simple HTTP security headers middleware;
- `/health` endpoint for checking that the application is running;
- reusable browser helper for copying text to clipboard;
- responsive card/table-based UI ideas.

The reused parts are generic infrastructure only. Attendance logic, database tables, QR workflow, roles, tests and UML model are specific to this course project.

## If virtual environment is broken

The scripts automatically recreate `venv` if `venv/bin/activate` is missing. Manual repair command:

```bash
rm -rf venv
./run_lan.sh
```
