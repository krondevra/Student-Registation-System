import hashlib
import os
import sqlite3
from pathlib import Path
from typing import Iterable

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR / "student_registration.db"


def get_db_path() -> Path:
    custom_path = os.getenv("STUDENT_REG_DB")
    if custom_path:
        return Path(custom_path).resolve()
    return DEFAULT_DB_PATH


def get_connection() -> sqlite3.Connection:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def hash_password(password: str, salt: str = "student-registration-system") -> str:
    raw = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return raw.hex()


SCHEMA_SQL: Iterable[str] = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('student', 'lecturer', 'administrator')),
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        lecturer_id INTEGER NOT NULL,
        FOREIGN KEY (lecturer_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS enrolments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        enrolled_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(student_id, course_id),
        FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS lecture_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        course_id INTEGER NOT NULL,
        lecturer_id INTEGER NOT NULL,
        topic TEXT NOT NULL,
        room TEXT NOT NULL,
        session_date TEXT NOT NULL,
        start_time TEXT NOT NULL,
        end_time TEXT NOT NULL,
        token TEXT NOT NULL UNIQUE,
        active INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
        FOREIGN KEY (lecturer_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS attendance_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        student_id INTEGER NOT NULL,
        registered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        status TEXT NOT NULL DEFAULT 'present',
        UNIQUE(session_id, student_id),
        FOREIGN KEY (session_id) REFERENCES lecture_sessions(id) ON DELETE CASCADE,
        FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """,
]


def init_db(reset: bool = False) -> None:
    db_path = get_db_path()
    if reset and db_path.exists():
        db_path.unlink()

    with get_connection() as connection:
        for statement in SCHEMA_SQL:
            connection.execute(statement)
        migrate_existing_schema(connection)
        seed_demo_data(connection)
        connection.commit()


def migrate_existing_schema(connection: sqlite3.Connection) -> None:
    """Apply small SQLite migrations for users who already have v1/v2 databases."""
    lecture_columns = {row[1] for row in connection.execute("PRAGMA table_info(lecture_sessions)").fetchall()}
    if "end_time" not in lecture_columns:
        connection.execute("ALTER TABLE lecture_sessions ADD COLUMN end_time TEXT NOT NULL DEFAULT ''")


def seed_demo_data(connection: sqlite3.Connection) -> None:
    user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count > 0:
        return

    users = [
        ("student1", hash_password("password123"), "Alice Student", "student"),
        ("student2", hash_password("password123"), "Bob Student", "student"),
        ("lecturer1", hash_password("password123"), "Dr. Laura Lecturer", "lecturer"),
        ("admin1", hash_password("password123"), "System Administrator", "administrator"),
    ]
    connection.executemany(
        "INSERT INTO users(username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
        users,
    )

    lecturer_id = connection.execute("SELECT id FROM users WHERE username = 'lecturer1'").fetchone()[0]
    courses = [
        ("SE101", "Software Engineering", lecturer_id),
        ("DB201", "Database Design", lecturer_id),
    ]
    connection.executemany(
        "INSERT INTO courses(code, name, lecturer_id) VALUES (?, ?, ?)",
        courses,
    )

    student1_id = connection.execute("SELECT id FROM users WHERE username = 'student1'").fetchone()[0]
    student2_id = connection.execute("SELECT id FROM users WHERE username = 'student2'").fetchone()[0]
    se101_id = connection.execute("SELECT id FROM courses WHERE code = 'SE101'").fetchone()[0]
    db201_id = connection.execute("SELECT id FROM courses WHERE code = 'DB201'").fetchone()[0]
    enrolments = [
        (student1_id, se101_id),
        (student2_id, se101_id),
        (student2_id, db201_id),
    ]
    connection.executemany(
        "INSERT INTO enrolments(student_id, course_id) VALUES (?, ?)",
        enrolments,
    )
