from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    id: int
    username: str
    full_name: str
    role: str

    def is_student(self) -> bool:
        return self.role == "student"

    def is_lecturer(self) -> bool:
        return self.role == "lecturer"

    def is_admin(self) -> bool:
        return self.role == "administrator"

    def display_label(self) -> str:
        return f"{self.full_name} ({self.role})"


@dataclass
class Student(User):
    student_number: str = ""

    def can_register_attendance(self) -> bool:
        return self.is_student()


@dataclass
class Lecturer(User):
    staff_number: str = ""

    def can_create_session(self) -> bool:
        return self.is_lecturer()


@dataclass
class Administrator(User):
    def can_view_overview(self) -> bool:
        return self.is_admin()


@dataclass
class Course:
    id: int
    code: str
    name: str
    lecturer_id: int

    def title(self) -> str:
        return f"{self.code} - {self.name}"


@dataclass
class Enrollment:
    id: int
    student_id: int
    course_id: int
    enrolled_at: str

    def is_for(self, student_id: int, course_id: int) -> bool:
        return self.student_id == student_id and self.course_id == course_id


@dataclass
class LectureSession:
    id: int
    course_id: int
    lecturer_id: int
    topic: str
    room: str
    session_date: str
    start_time: str
    end_time: str
    token: str
    active: int
    created_at: str

    def is_active(self) -> bool:
        return bool(self.active)

    def registration_path(self) -> str:
        return f"/a/{self.token}"

    def schedule_label(self) -> str:
        if self.end_time:
            return f"{self.session_date} {self.start_time}-{self.end_time}"
        return f"{self.session_date} {self.start_time}"

    def status_label(self) -> str:
        return "Open" if self.is_active() else "Closed"


@dataclass
class AttendanceRecord:
    id: int
    session_id: int
    student_id: int
    registered_at: str
    status: str

    def is_present(self) -> bool:
        return self.status == "present"


@dataclass
class AttendanceResult:
    success: bool
    title: str
    message: str
    status_code: str

    def is_error(self) -> bool:
        return not self.success
