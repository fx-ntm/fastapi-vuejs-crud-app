import hashlib
import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from db.database import get_session
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from models import LoginSession, User
from pwdlib import PasswordHash
from pydantic import BaseModel, Field
from sqlmodel import Session, select

router = APIRouter(prefix="/api/auth", tags=["auth"])
password_hash = PasswordHash.recommended()
dummy_hash = password_hash.hash(secrets.token_urlsafe(32))
COOKIE_NAME = "session"
SESSION_DURATION = timedelta(hours=12)
DatabaseSession = Annotated[Session, Depends(get_session)]


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def cookie_secure() -> bool:
    value = os.environ.get("AUTH_COOKIE_SECURE", "false").lower()
    if value not in {"true", "false"}:
        raise RuntimeError("AUTH_COOKIE_SECURE must be true or false")
    return value == "true"


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=1024)


class UserResponse(BaseModel):
    username: str


def current_user(request: Request, session: DatabaseSession) -> User:
    token = request.cookies.get(COOKIE_NAME)
    login_session = session.get(LoginSession, hash_token(token)) if token else None
    if login_session and login_session.expires_at > utc_now():
        user = session.get(User, login_session.user_id)
        if user and user.is_active:
            return user
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")


@router.post("/login", response_model=UserResponse)
def login(data: LoginRequest, request: Request, response: Response, session: DatabaseSession):
    user = session.exec(select(User).where(User.username == data.username)).first()
    valid_password = password_hash.verify(
        data.password, user.password_hash if user else dummy_hash
    )
    if not user or not user.is_active or not valid_password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    old_token = request.cookies.get(COOKIE_NAME)
    if old_token:
        old_session = session.get(LoginSession, hash_token(old_token))
        if old_session:
            session.delete(old_session)

    token = secrets.token_urlsafe(32)
    assert user.id is not None
    session.add(LoginSession(
        token_hash=hash_token(token),
        user_id=user.id,
        expires_at=utc_now() + SESSION_DURATION,
    ))
    session.commit()
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=int(SESSION_DURATION.total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    return UserResponse(username=user.username)


@router.get("/me", response_model=UserResponse)
def me(user: Annotated[User, Depends(current_user)]):
    return UserResponse(username=user.username)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, session: DatabaseSession):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        login_session = session.get(LoginSession, hash_token(token))
        if login_session:
            session.delete(login_session)
            session.commit()
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=cookie_secure(), samesite="strict")
