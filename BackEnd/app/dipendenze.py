from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.modelli import UserDB
from app.sicurezza import COOKIE_NAME, decode_access_token


def not_authenticated():
    return HTTPException(
        status_code=401,
        detail={
            "code": "not_authenticated",
            "message": "Devi effettuare l'accesso",
            "field": None,
        },
    )


def get_current_user(request: Request, db: Session = Depends(get_db)) -> UserDB:
    token = request.cookies.get(COOKIE_NAME)
    if token is None:
        raise not_authenticated()
    user_id = decode_access_token(token)
    if user_id is None:
        raise not_authenticated()
    user = db.get(UserDB, user_id)
    if user is None:
        raise not_authenticated()
    if user.suspended_at is not None:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "account_suspended",
                "message": "Il tuo account è sospeso",
                "field": None,
            },
        )
    return user
