import secrets
from typing import Optional

from fastapi import Request

from .models import User
from .repositories import UserRepository

SESSION_COOKIE = "srs_session"
_sessions: dict[str, int] = {}


class SessionManager:
    def __init__(self, users: UserRepository | None = None):
        self.users = users or UserRepository()

    def create_session(self, user: User) -> str:
        token = secrets.token_urlsafe(32)
        _sessions[token] = user.id
        return token

    def get_user(self, request: Request) -> Optional[User]:
        token = request.cookies.get(SESSION_COOKIE)
        if not token:
            return None
        user_id = _sessions.get(token)
        if user_id is None:
            return None
        return self.users.get_by_id(user_id)

    def destroy_session(self, token: str | None) -> None:
        if token:
            _sessions.pop(token, None)


def clear_sessions() -> None:
    _sessions.clear()
