import secrets
from typing import Any, Optional

from .database import hash_password
from .models import AttendanceResult, LectureSession, User
from .repositories import (
    AttendanceRepository,
    CourseRepository,
    EnrollmentRepository,
    LectureSessionRepository,
    UserRepository,
)


class AuthService:
    def __init__(self, users: UserRepository | None = None):
        self.users = users or UserRepository()

    def authenticate(self, username: str, password: str) -> Optional[User]:
        row = self.users.get_by_username_with_hash(username)
        if row is None:
            return None
        if row["password_hash"] != hash_password(password):
            return None
        return User(id=row["id"], username=row["username"], full_name=row["full_name"], role=row["role"])


class CourseService:
    def __init__(self, courses: CourseRepository | None = None, enrolments: EnrollmentRepository | None = None):
        self.courses = courses or CourseRepository()
        self.enrolments = enrolments or EnrollmentRepository()

    def courses_for_lecturer(self, lecturer_id: int):
        return self.courses.list_for_lecturer(lecturer_id)

    def enrolments_for_student(self, student_id: int):
        return self.enrolments.list_for_student(student_id)

    def all_courses(self) -> list[dict[str, Any]]:
        return self.courses.list_all()


class LectureService:
    def __init__(self, sessions: LectureSessionRepository | None = None, courses: CourseRepository | None = None):
        self.sessions = sessions or LectureSessionRepository()
        self.courses = courses or CourseRepository()

    def create_session(self, lecturer_id: int, course_id: int, topic: str, room: str, session_date: str, start_time: str, end_time: str) -> LectureSession:
        if not self.courses.lecturer_owns_course(lecturer_id, course_id):
            raise PermissionError("The lecturer can create sessions only for assigned courses.")
        cleaned_topic = topic.strip()
        cleaned_room = room.strip()
        if not cleaned_topic or not cleaned_room or not session_date or not start_time or not end_time:
            raise ValueError("All lecture session fields are required.")
        if end_time <= start_time:
            raise ValueError("End time must be later than start time.")
        token = secrets.token_urlsafe(18)
        return self.sessions.create(course_id, lecturer_id, cleaned_topic, cleaned_room, session_date, start_time, end_time, token)

    def close_session(self, lecturer_id: int, session_id: int) -> bool:
        session = self.sessions.get(session_id)
        if session is None or session.lecturer_id != lecturer_id:
            return False
        return self.sessions.close(session_id, lecturer_id)

    def lecturer_sessions(self, lecturer_id: int) -> list[dict[str, Any]]:
        return self.sessions.list_for_lecturer(lecturer_id)

    def all_sessions(self) -> list[dict[str, Any]]:
        return self.sessions.list_all()

    def active_sessions_for_student(self, student_id: int) -> list[dict[str, Any]]:
        return self.sessions.active_for_student(student_id)

    def session_by_token(self, token: str) -> Optional[LectureSession]:
        return self.sessions.get_by_token(token)


class AttendanceService:
    def __init__(
        self,
        sessions: LectureSessionRepository | None = None,
        attendance: AttendanceRepository | None = None,
        enrolments: EnrollmentRepository | None = None,
    ):
        self.sessions = sessions or LectureSessionRepository()
        self.attendance = attendance or AttendanceRepository()
        self.enrolments = enrolments or EnrollmentRepository()

    def register_by_token(self, token: str, student: User) -> AttendanceResult:
        if not student.is_student():
            return AttendanceResult(False, "Registration denied", "Only students can register attendance.", "wrong_role")

        session = self.sessions.get_by_token(token)
        if session is None:
            return AttendanceResult(False, "Invalid link", "The attendance registration link was not found.", "invalid_token")
        if not session.is_active():
            return AttendanceResult(False, "Session closed", "This lecture session is not active.", "inactive_session")
        if not self.enrolments.is_student_enrolled(student.id, session.course_id):
            return AttendanceResult(False, "Not enrolled", "You are not enrolled in this course, so attendance cannot be registered.", "not_enrolled")
        if self.attendance.exists(session.id, student.id):
            return AttendanceResult(False, "Duplicate registration prevented", "Your attendance for this lecture session is already registered.", "duplicate")

        self.attendance.add(session.id, student.id)
        return AttendanceResult(True, "Attendance registered", "Your attendance was registered successfully.", "registered")

    def student_history(self, student_id: int) -> list[dict[str, Any]]:
        return self.attendance.history_for_student(student_id)


class ReportService:
    def __init__(self, attendance: AttendanceRepository | None = None):
        self.attendance = attendance or AttendanceRepository()

    def lecturer_report(self, lecturer_id: int) -> list[dict[str, Any]]:
        return self.attendance.report_for_lecturer(lecturer_id)


class AdminService:
    def __init__(
        self,
        users: UserRepository | None = None,
        courses: CourseRepository | None = None,
        enrolments: EnrollmentRepository | None = None,
        sessions: LectureSessionRepository | None = None,
    ):
        self.users = users or UserRepository()
        self.courses = courses or CourseRepository()
        self.enrolments = enrolments or EnrollmentRepository()
        self.sessions = sessions or LectureSessionRepository()

    def overview(self) -> dict[str, Any]:
        return {
            "users": self.users.list_all(),
            "courses": self.courses.list_all(),
            "enrolments": self.enrolments.list_with_names(),
            "sessions": self.sessions.list_all(),
        }
