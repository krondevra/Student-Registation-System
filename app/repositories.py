import sqlite3
from typing import Any, Optional

from .database import get_connection
from .models import AttendanceRecord, Course, LectureSession, User


def _row_to_user(row: sqlite3.Row | None) -> Optional[User]:
    if row is None:
        return None
    return User(id=row["id"], username=row["username"], full_name=row["full_name"], role=row["role"])


def _row_to_course(row: sqlite3.Row | None) -> Optional[Course]:
    if row is None:
        return None
    return Course(id=row["id"], code=row["code"], name=row["name"], lecturer_id=row["lecturer_id"])


def _row_to_session(row: sqlite3.Row | None) -> Optional[LectureSession]:
    if row is None:
        return None
    return LectureSession(
        id=row["id"],
        course_id=row["course_id"],
        lecturer_id=row["lecturer_id"],
        topic=row["topic"],
        room=row["room"],
        session_date=row["session_date"],
        start_time=row["start_time"],
        end_time=row["end_time"],
        token=row["token"],
        active=row["active"],
        created_at=row["created_at"],
    )


class UserRepository:
    def get_by_username_with_hash(self, username: str) -> Optional[sqlite3.Row]:
        with get_connection() as connection:
            return connection.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

    def get_by_id(self, user_id: int) -> Optional[User]:
        with get_connection() as connection:
            row = connection.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_user(row)

    def list_all(self) -> list[User]:
        with get_connection() as connection:
            rows = connection.execute("SELECT * FROM users ORDER BY role, full_name").fetchall()
        return [_row_to_user(row) for row in rows if row is not None]

    def list_students(self) -> list[User]:
        with get_connection() as connection:
            rows = connection.execute("SELECT * FROM users WHERE role = 'student' ORDER BY full_name").fetchall()
        return [_row_to_user(row) for row in rows if row is not None]


class CourseRepository:
    def get(self, course_id: int) -> Optional[Course]:
        with get_connection() as connection:
            row = connection.execute("SELECT * FROM courses WHERE id = ?", (course_id,)).fetchone()
        return _row_to_course(row)

    def list_all(self) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT courses.*, users.full_name AS lecturer_name
                FROM courses
                JOIN users ON users.id = courses.lecturer_id
                ORDER BY courses.code
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def list_for_lecturer(self, lecturer_id: int) -> list[Course]:
        with get_connection() as connection:
            rows = connection.execute(
                "SELECT * FROM courses WHERE lecturer_id = ? ORDER BY code", (lecturer_id,)
            ).fetchall()
        return [_row_to_course(row) for row in rows if row is not None]

    def lecturer_owns_course(self, lecturer_id: int, course_id: int) -> bool:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM courses WHERE id = ? AND lecturer_id = ?", (course_id, lecturer_id)
            ).fetchone()
        return row is not None


class EnrollmentRepository:
    def is_student_enrolled(self, student_id: int, course_id: int) -> bool:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM enrolments WHERE student_id = ? AND course_id = ?",
                (student_id, course_id),
            ).fetchone()
        return row is not None

    def list_for_student(self, student_id: int) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT courses.code, courses.name, enrolments.enrolled_at
                FROM enrolments
                JOIN courses ON courses.id = enrolments.course_id
                WHERE enrolments.student_id = ?
                ORDER BY courses.code
                """,
                (student_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_with_names(self) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT students.full_name AS student_name, courses.code, courses.name, enrolments.enrolled_at
                FROM enrolments
                JOIN users AS students ON students.id = enrolments.student_id
                JOIN courses ON courses.id = enrolments.course_id
                ORDER BY courses.code, students.full_name
                """
            ).fetchall()
        return [dict(row) for row in rows]


class LectureSessionRepository:
    def create(self, course_id: int, lecturer_id: int, topic: str, room: str, session_date: str, start_time: str, end_time: str, token: str) -> LectureSession:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO lecture_sessions(course_id, lecturer_id, topic, room, session_date, start_time, end_time, token)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (course_id, lecturer_id, topic, room, session_date, start_time, end_time, token),
            )
            connection.commit()
            session_id = cursor.lastrowid
            row = connection.execute("SELECT * FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()
        session = _row_to_session(row)
        if session is None:
            raise RuntimeError("Lecture session was not created")
        return session

    def get(self, session_id: int) -> Optional[LectureSession]:
        with get_connection() as connection:
            row = connection.execute("SELECT * FROM lecture_sessions WHERE id = ?", (session_id,)).fetchone()
        return _row_to_session(row)

    def get_by_token(self, token: str) -> Optional[LectureSession]:
        with get_connection() as connection:
            row = connection.execute("SELECT * FROM lecture_sessions WHERE token = ?", (token,)).fetchone()
        return _row_to_session(row)

    def close(self, session_id: int, lecturer_id: int) -> bool:
        with get_connection() as connection:
            cursor = connection.execute(
                "UPDATE lecture_sessions SET active = 0 WHERE id = ? AND lecturer_id = ?",
                (session_id, lecturer_id),
            )
            connection.commit()
        return cursor.rowcount > 0

    def active_for_student(self, student_id: int) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT lecture_sessions.*, courses.code AS course_code, courses.name AS course_name,
                       users.full_name AS lecturer_name
                FROM lecture_sessions
                JOIN courses ON courses.id = lecture_sessions.course_id
                JOIN enrolments ON enrolments.course_id = courses.id
                JOIN users ON users.id = lecture_sessions.lecturer_id
                WHERE enrolments.student_id = ? AND lecture_sessions.active = 1
                ORDER BY lecture_sessions.session_date DESC, lecture_sessions.start_time DESC
                """,
                (student_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_for_lecturer(self, lecturer_id: int) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT lecture_sessions.*, courses.code AS course_code, courses.name AS course_name,
                       COUNT(attendance_records.id) AS attendance_count
                FROM lecture_sessions
                JOIN courses ON courses.id = lecture_sessions.course_id
                LEFT JOIN attendance_records ON attendance_records.session_id = lecture_sessions.id
                WHERE lecture_sessions.lecturer_id = ?
                GROUP BY lecture_sessions.id
                ORDER BY lecture_sessions.created_at DESC
                """,
                (lecturer_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_all(self) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT lecture_sessions.*, courses.code AS course_code, courses.name AS course_name,
                       users.full_name AS lecturer_name
                FROM lecture_sessions
                JOIN courses ON courses.id = lecture_sessions.course_id
                JOIN users ON users.id = lecture_sessions.lecturer_id
                ORDER BY lecture_sessions.created_at DESC
                """
            ).fetchall()
        return [dict(row) for row in rows]


class AttendanceRepository:
    def add(self, session_id: int, student_id: int) -> AttendanceRecord:
        with get_connection() as connection:
            cursor = connection.execute(
                "INSERT INTO attendance_records(session_id, student_id) VALUES (?, ?)",
                (session_id, student_id),
            )
            connection.commit()
            row = connection.execute(
                "SELECT * FROM attendance_records WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return AttendanceRecord(
            id=row["id"],
            session_id=row["session_id"],
            student_id=row["student_id"],
            registered_at=row["registered_at"],
            status=row["status"],
        )

    def exists(self, session_id: int, student_id: int) -> bool:
        with get_connection() as connection:
            row = connection.execute(
                "SELECT 1 FROM attendance_records WHERE session_id = ? AND student_id = ?",
                (session_id, student_id),
            ).fetchone()
        return row is not None

    def history_for_student(self, student_id: int) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT attendance_records.registered_at, attendance_records.status,
                       lecture_sessions.topic, lecture_sessions.room, lecture_sessions.session_date, lecture_sessions.start_time, lecture_sessions.end_time,
                       courses.code AS course_code, courses.name AS course_name
                FROM attendance_records
                JOIN lecture_sessions ON lecture_sessions.id = attendance_records.session_id
                JOIN courses ON courses.id = lecture_sessions.course_id
                WHERE attendance_records.student_id = ?
                ORDER BY attendance_records.registered_at DESC
                """,
                (student_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def report_for_lecturer(self, lecturer_id: int) -> list[dict[str, Any]]:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT attendance_records.registered_at, attendance_records.status,
                       students.full_name AS student_name, students.username AS student_username,
                       lecture_sessions.topic, lecture_sessions.session_date, lecture_sessions.start_time, lecture_sessions.end_time, lecture_sessions.room,
                       courses.code AS course_code, courses.name AS course_name
                FROM attendance_records
                JOIN users AS students ON students.id = attendance_records.student_id
                JOIN lecture_sessions ON lecture_sessions.id = attendance_records.session_id
                JOIN courses ON courses.id = lecture_sessions.course_id
                WHERE lecture_sessions.lecturer_id = ?
                ORDER BY lecture_sessions.session_date DESC, lecture_sessions.start_time DESC, students.full_name
                """,
                (lecturer_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def count_for_session(self, session_id: int) -> int:
        with get_connection() as connection:
            return connection.execute(
                "SELECT COUNT(*) FROM attendance_records WHERE session_id = ?", (session_id,)
            ).fetchone()[0]
