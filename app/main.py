from contextlib import asynccontextmanager
import os
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote, urlparse

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .auth import SESSION_COOKIE, SessionManager, clear_sessions
from .database import init_db
from .qr_service import QRCodeService
from .repositories import CourseRepository, LectureSessionRepository
from .services import AdminService, AttendanceService, AuthService, CourseService, LectureService, ReportService

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"
TEMPLATE_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"

@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db(reset=False)
    yield


app = FastAPI(title="Student Registration System", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))

session_manager = SessionManager()
auth_service = AuthService()
course_service = CourseService()
lecture_service = LectureService()
attendance_service = AttendanceService()
report_service = ReportService()
admin_service = AdminService()
qr_service = QRCodeService()


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=303)


def current_user(request: Request):
    return session_manager.get_user(request)


def login_redirect(request: Request) -> RedirectResponse:
    target = quote(str(request.url.path))
    return redirect(f"/login?next={target}")


def dashboard_for_role(role: str) -> str:
    if role == "student":
        return "/student/dashboard"
    if role == "lecturer":
        return "/lecturer/dashboard"
    if role == "administrator":
        return "/admin/overview"
    return "/login"


def public_base_url(request: Request) -> str:
    configured_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if configured_url:
        return configured_url
    return str(request.base_url).rstrip("/")


def extract_attendance_token(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        return ""
    if "/a/" in cleaned:
        path = urlparse(cleaned).path if "://" in cleaned else cleaned
        return path.split("/a/", 1)[1].split("/", 1)[0].strip()
    return cleaned


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    user = current_user(request)
    if user:
        return redirect(dashboard_for_role(user.role))
    return redirect("/login")


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: str = ""):
    return templates.TemplateResponse(request, "login.html", {"error": "", "next": next})


@app.post("/login")
def login_action(request: Request, username: str = Form(""), password: str = Form(""), next: str = Form("")):
    user = auth_service.authenticate(username.strip(), password)
    if user is None:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Invalid username or password.", "next": next},
            status_code=401,
        )
    token = session_manager.create_session(user)
    response = redirect(next or dashboard_for_role(user.role))
    response.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax")
    return response


@app.get("/logout")
def logout(request: Request):
    session_manager.destroy_session(request.cookies.get(SESSION_COOKIE))
    response = redirect("/login")
    response.delete_cookie(SESSION_COOKIE)
    return response


@app.get("/student/dashboard", response_class=HTMLResponse)
def student_dashboard(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_student():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Student role is required.", "success": False}, status_code=403)
    history = attendance_service.student_history(user.id)
    enrolments = course_service.enrolments_for_student(user.id)
    active_sessions = lecture_service.active_sessions_for_student(user.id)
    return templates.TemplateResponse(
        request,
        "student_dashboard.html",
        {"user": user, "history": history, "enrolments": enrolments, "active_sessions": active_sessions},
    )


@app.get("/student/scan", response_class=HTMLResponse)
def student_scan_page(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_student():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Student role is required.", "success": False}, status_code=403)
    return templates.TemplateResponse(request, "student_scan.html", {"user": user})


@app.post("/student/register-token")
def student_register_token(request: Request, attendance_link_or_code: str = Form("")):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_student():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Student role is required.", "success": False}, status_code=403)
    token = extract_attendance_token(attendance_link_or_code)
    if not token:
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Invalid code", "message": "Enter a valid attendance link or QR code value.", "success": False}, status_code=400)
    return redirect(f"/a/{quote(token)}")


@app.get("/lecturer/dashboard", response_class=HTMLResponse)
def lecturer_dashboard(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_lecturer():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Lecturer role is required.", "success": False}, status_code=403)
    courses = course_service.courses_for_lecturer(user.id)
    sessions = lecture_service.lecturer_sessions(user.id)
    return templates.TemplateResponse(request, "lecturer_dashboard.html", {"user": user, "courses": courses, "sessions": sessions, "today": date.today().isoformat(), "now": datetime.now().strftime("%H:%M")})


@app.post("/lecturer/sessions/create")
def create_lecture_session(
    request: Request,
    course_id: int = Form(...),
    topic: str = Form(...),
    room: str = Form(...),
    session_date: str = Form(...),
    start_time: str = Form(...),
    end_time: str = Form(...),
):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_lecturer():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Lecturer role is required.", "success": False}, status_code=403)
    try:
        session = lecture_service.create_session(user.id, course_id, topic, room, session_date, start_time, end_time)
    except (ValueError, PermissionError) as error:
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Session was not created", "message": str(error), "success": False}, status_code=400)
    return redirect(f"/lecturer/session/{session.id}")


@app.get("/lecturer/session/{session_id}", response_class=HTMLResponse)
def lecturer_session_detail(request: Request, session_id: int):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_lecturer():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Lecturer role is required.", "success": False}, status_code=403)
    session = LectureSessionRepository().get(session_id)
    if session is None or session.lecturer_id != user.id:
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Not found", "message": "Lecture session was not found.", "success": False}, status_code=404)
    course = CourseRepository().get(session.course_id)
    registration_url = public_base_url(request) + session.registration_path()
    qr_data_url = qr_service.make_data_url(registration_url)
    attendance_count = AttendanceService().attendance.count_for_session(session.id)
    return templates.TemplateResponse(
        request,
        "session_detail.html",
        {"user": user, "session": session, "course": course, "registration_url": registration_url, "qr_data_url": qr_data_url, "attendance_count": attendance_count},
    )


@app.post("/lecturer/session/{session_id}/close")
def close_lecture_session(request: Request, session_id: int):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_lecturer():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Lecturer role is required.", "success": False}, status_code=403)
    closed = lecture_service.close_session(user.id, session_id)
    if not closed:
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Session was not closed", "message": "Lecture session was not found or does not belong to the current lecturer.", "success": False}, status_code=404)
    return redirect(f"/lecturer/session/{session_id}")


@app.get("/a/{token}", response_class=HTMLResponse)
def attend_by_token(request: Request, token: str):
    user = current_user(request)
    if not user:
        return redirect(f"/login?next=/a/{quote(token)}")
    result = attendance_service.register_by_token(token, user)
    return templates.TemplateResponse(request, "attendance_result.html", {"user": user, "result": result}, status_code=200 if result.success else 409)


@app.get("/lecturer/report", response_class=HTMLResponse)
def lecturer_report(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_lecturer():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Lecturer role is required.", "success": False}, status_code=403)
    report = report_service.lecturer_report(user.id)
    return templates.TemplateResponse(request, "lecturer_report.html", {"user": user, "report": report})


@app.get("/admin/overview", response_class=HTMLResponse)
def admin_overview(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request)
    if not user.is_admin():
        return templates.TemplateResponse(request, "message.html", {"user": user, "title": "Access denied", "message": "Administrator role is required.", "success": False}, status_code=403)
    overview = admin_service.overview()
    return templates.TemplateResponse(request, "admin_overview.html", {"user": user, "overview": overview})


@app.post("/dev/reset")
def reset_demo_database():
    init_db(reset=True)
    clear_sessions()
    return {"status": "database reset and demo data inserted"}
