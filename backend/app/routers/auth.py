from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db import User, get_db
from backend.app.schemas import Login, ProfileUpdate, Register
from backend.app.security import create_token, current_user, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


def public(user: User) -> dict:
    return {"id": user.id, "full_name": user.full_name, "email": user.email,
            "avatar_id": user.avatar_id, "settings": user.settings or {}}


@router.post("/register", status_code=201)
def register(body: Register, db: Session = Depends(get_db)):
    user = User(full_name=body.full_name.strip(), email=body.email.strip().lower(),
                password_hash=hash_password(body.password), settings={})
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists.")
    return {"token": create_token(user.id), "user": public(user)}


@router.post("/login")
def login(body: Login, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password.")
    return {"token": create_token(user.id), "user": public(user)}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return public(user)


@router.patch("/me")
def update(body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user = db.get(User, user.id)
    if body.full_name:
        user.full_name = body.full_name.strip()
    if body.avatar_id is not None:
        user.avatar_id = body.avatar_id or None
    if body.settings is not None:
        user.settings = {**(user.settings or {}), **body.settings}
    db.commit()
    return public(user)
