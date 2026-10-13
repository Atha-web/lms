import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from .. import ratelimit
from ..config import settings
from ..db import get_db
from ..models import OtpCode, Role, User
from ..security import create_token, current_user, hash_secret, verify_secret

router = APIRouter(prefix="/api/auth", tags=["auth"])

SELF_SERVICE_ROLES = {Role.student.value, Role.teacher.value}  # admins are provisioned, never self-registered


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role: str = Role.student.value
    grade: str | None = None
    language: str = "en"
    school_id: int | None = None


class UserOut(BaseModel):
    id: int
    name: str
    email: str | None
    phone: str | None
    role: str
    grade: str | None
    language: str
    school_id: int | None


def user_out(u: User) -> UserOut:
    return UserOut(id=u.id, name=u.name, email=u.email, phone=u.phone, role=u.role, grade=u.grade,
                   language=u.language, school_id=u.school_id)


@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if body.role not in SELF_SERVICE_ROLES:
        raise HTTPException(400, "Role not available for self-registration")
    if body.language not in ("en", "si", "ta") or (body.grade and body.grade not in ("OL", "12", "13")):
        raise HTTPException(400, "Invalid language or grade")
    if db.query(User).filter_by(email=body.email.lower()).first():
        raise HTTPException(409, "Email already registered")
    user = User(name=body.name, email=body.email.lower(), password_hash=hash_secret(body.password),
                role=body.role, grade=body.grade, language=body.language, school_id=body.school_id)
    db.add(user)
    db.commit()
    return {"access_token": create_token(user.id), "token_type": "bearer", "user": user_out(user)}


@router.post("/login")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    key = f"login:{request.client.host if request.client else '?'}:{form.username.lower()}"
    ratelimit.check(key)  # 5 wrong passwords in 10 minutes locks this address + email pair for the rest of the window
    user = db.query(User).filter_by(email=form.username.lower()).first()
    if not user or not user.password_hash or not verify_secret(form.password, user.password_hash):
        ratelimit.fail(key)
        raise HTTPException(401, "Incorrect email or password")
    ratelimit.clear(key)
    return {"access_token": create_token(user.id), "token_type": "bearer", "user": user_out(user)}


class OtpRequest(BaseModel):
    phone: str = Field(pattern=r"^\+?\d{9,15}$")


@router.post("/otp/request")
def otp_request(body: OtpRequest, db: Session = Depends(get_db)):
    """Parent phone login. A parent account must already be linked by a student (see /link-parent)."""
    ratelimit.fail(f"otp-request:{body.phone}")  # every request counts, so codes cannot be spammed
    ratelimit.check(f"otp-request:{body.phone}", limit=6, window=600)
    if not db.query(User).filter_by(phone=body.phone, role=Role.parent.value).first():
        raise HTTPException(404, "No parent account for this number")
    code = f"{secrets.randbelow(10**6):06d}"
    db.add(OtpCode(phone=body.phone, code_hash=hash_secret(code),
                   expires_at=datetime.now(timezone.utc) + timedelta(minutes=5)))
    db.commit()
    # Production: send via SMS gateway. Dev mode echoes the code so the flow is testable.
    return {"sent": True, **({"dev_code": code} if settings.otp_dev_mode else {})}


class OtpVerify(BaseModel):
    phone: str
    code: str


@router.post("/otp/verify")
def otp_verify(body: OtpVerify, db: Session = Depends(get_db)):
    ratelimit.check(f"otp-verify:{body.phone}")
    now = datetime.now(timezone.utc)
    otps = db.query(OtpCode).filter_by(phone=body.phone, used=False).order_by(OtpCode.id.desc()).limit(3).all()
    for otp in otps:
        exp = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
        if exp > now and verify_secret(body.code, otp.code_hash):
            otp.used = True
            user = db.query(User).filter_by(phone=body.phone, role=Role.parent.value).first()
            db.commit()
            ratelimit.clear(f"otp-verify:{body.phone}")
            return {"access_token": create_token(user.id), "token_type": "bearer", "user": user_out(user)}
    ratelimit.fail(f"otp-verify:{body.phone}")
    raise HTTPException(401, "Invalid or expired code")


class LinkParent(BaseModel):
    phone: str = Field(pattern=r"^\+?\d{9,15}$")
    name: str = "Parent"


@router.post("/link-parent")
def link_parent(body: LinkParent, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != Role.student.value:
        raise HTTPException(403, "Only students can link a parent")
    parent = db.query(User).filter_by(phone=body.phone).first()
    if parent and parent.role != Role.parent.value:
        raise HTTPException(409, "That number belongs to a non-parent account")
    if not parent:
        parent = User(name=body.name, phone=body.phone, role=Role.parent.value, language=user.language)
        db.add(parent)
        db.flush()
    user.parent_id = parent.id
    db.commit()
    return {"linked": True, "parent_id": parent.id}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user_out(user)


class ProfileUpdate(BaseModel):
    language: str | None = None
    private_mode: bool | None = None
    grade: str | None = None


@router.patch("/me", response_model=UserOut)
def update_me(body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.language is not None:
        if body.language not in ("en", "si", "ta"):
            raise HTTPException(400, "Invalid language")
        user.language = body.language
    if body.private_mode is not None:
        user.private_mode = body.private_mode
    if body.grade is not None:
        if body.grade not in ("OL", "12", "13"):
            raise HTTPException(400, "Invalid grade")
        user.grade = body.grade
    db.commit()
    return user_out(user)


# ---------------- password reset ----------------
# The reset code is e-mailed in production. There is no mail gateway yet, so in dev mode (LMS_OTP_DEV_MODE=true) the code is
# returned in the response, exactly like the parent OTP; turn dev mode off before a real deployment and plug in e-mail.
def _reset_key(email: str) -> str:
    return "reset:" + hashlib.sha1(email.lower().encode()).hexdigest()[:20]  # fits OtpCode.phone (30 chars)


class ResetRequest(BaseModel):
    email: EmailStr


@router.post("/password-reset/request")
def password_reset_request(body: ResetRequest, request: Request, db: Session = Depends(get_db)):
    email = body.email.lower()
    key = f"reset-request:{request.client.host if request.client else '?'}:{email}"
    ratelimit.fail(key)
    ratelimit.check(key, limit=6, window=600)
    user = db.query(User).filter_by(email=email).first()
    out: dict = {"sent": True}  # same answer for unknown addresses, so nobody can probe which e-mails are registered
    if user and user.password_hash:
        code = f"{secrets.randbelow(10**6):06d}"
        db.add(OtpCode(phone=_reset_key(email), code_hash=hash_secret(code), expires_at=datetime.now(timezone.utc) + timedelta(minutes=15)))
        db.commit()
        if settings.otp_dev_mode:
            out["dev_code"] = code
    return out


class ResetConfirm(BaseModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=12)
    new_password: str = Field(min_length=8, max_length=72)


@router.post("/password-reset/confirm")
def password_reset_confirm(body: ResetConfirm, db: Session = Depends(get_db)):
    email = body.email.lower()
    key = f"reset-confirm:{email}"
    ratelimit.check(key)
    now = datetime.now(timezone.utc)
    user = db.query(User).filter_by(email=email).first()
    otps = db.query(OtpCode).filter_by(phone=_reset_key(email), used=False).order_by(OtpCode.id.desc()).limit(3).all()
    for otp in otps:
        exp = otp.expires_at if otp.expires_at.tzinfo else otp.expires_at.replace(tzinfo=timezone.utc)
        if user and exp > now and verify_secret(body.code, otp.code_hash):
            for o in db.query(OtpCode).filter_by(phone=_reset_key(email), used=False):
                o.used = True  # one reset per request: all outstanding codes die together
            user.password_hash = hash_secret(body.new_password)
            db.commit()
            ratelimit.clear(key)
            return {"reset": True}
    ratelimit.fail(key)
    raise HTTPException(400, "Invalid or expired code")
