import os

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.costanti import DEFAULT_CATEGORIES
from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import CategoryDB, CurrentAccountDB, UserDB
from app.schemi import UserLogin, UserOut, UserRegister
from app.sicurezza import (
    COOKIE_NAME,
    DUMMY_PASSWORD_HASH,
    JWT_EXPIRE_MINUTES,
    create_access_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


COOKIE_SECURE = os.environ.get("ENV", "dev") != "dev"


def set_auth_cookie(response: Response, user_id: int) -> None:
    token = create_access_token(user_id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRE_MINUTES * 60,
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )


@router.post("/register", status_code=201, response_model=UserOut)
def register(data: UserRegister, response: Response, db: Session = Depends(get_db)):
    user = UserDB(
        name=data.name,
        surname=data.surname,
        email=data.email,
        password_hash=hash_password(data.password),
        date_of_birth=data.date_of_birth,
    )
    db.add(user)
    db.flush()

    db.add(CurrentAccountDB(users_id=user.id, name="Conto principale"))
    db.add_all(
        CategoryDB(users_id=user.id, **category) for category in DEFAULT_CATEGORIES
    )
    db.commit()

    set_auth_cookie(response, user.id)
    return user


@router.post("/login", response_model=UserOut)
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.scalars(select(UserDB).where(UserDB.email == data.email)).one_or_none()

    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    password_ok = verify_password(data.password, password_hash)

    if user is None or not password_ok:
        raise HTTPException(
            status_code=401,
            detail={
                "code": "invalid_credentials",
                "message": "Email o password non corretti",
                "field": None,
            },
        )

    set_auth_cookie(response, user.id)
    return user


@router.get("/me", response_model=UserOut)
def me(user: UserDB = Depends(get_current_user)):
    return user


@router.post("/logout", status_code=204)
def logout(response: Response):
    clear_auth_cookie(response)
