import secrets

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import User
from ..schemas import Login, Register
from ..security import current_user, hash_password, make_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _out(u, token=True):
    d = {"user": {"id": u.id, "name": u.name, "email": None if u.is_guest else u.email, "is_guest": u.is_guest}}
    return d | ({"token": make_token(u)} if token else {})


@router.post("/register", status_code=201)
def register(body: Register, db: Session = Depends(get_db)):
    u = User(name=body.name.strip(), email=body.email, password_hash=hash_password(body.password))
    db.add(u)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists")
    return _out(u)


@router.post("/login")
def login(body: Login, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not u or u.is_guest or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    return _out(u)


@router.post("/guest", status_code=201)
def guest(db: Session = Depends(get_db)):
    tag = secrets.token_hex(8)
    u = User(name="Guest", email=f"guest-{tag}@guest.invalid", password_hash="-", is_guest=True)
    db.add(u)
    db.commit()
    return _out(u)


@router.get("/me")
def me(u: User = Depends(current_user)):
    return _out(u, token=False)
