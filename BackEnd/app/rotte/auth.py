import os

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.costanti import DEFAULT_CATEGORIES
from app.database import get_db
from app.modelli import CategoryDB, CurrentAccountDB, UserDB
from app.schemi import UserOut, UserRegister
from app.sicurezza import JWT_EXPIRE_MINUTES, create_access_token, hash_password

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "access_token"
# In locale si lavora in http: il cookie "secure" non verrebbe mai inviato.
COOKIE_SECURE = os.environ.get("ENV", "dev") != "dev"


def set_auth_cookie(response: Response, user_id: int) -> None:
    token = create_access_token(user_id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=JWT_EXPIRE_MINUTES
        * 60,  # max_age è in secondi, i minuti vanno convertiti
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        path="/",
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
    db.flush()  # INSERT inviato: Postgres genera user.id, ma non è ancora definitivo

    db.add(CurrentAccountDB(users_id=user.id, name="Conto principale"))
    db.add_all(
        CategoryDB(users_id=user.id, **category) for category in DEFAULT_CATEGORIES
    )
    db.commit()  # un solo commit: utente, conto e categorie insieme o niente

    set_auth_cookie(response, user.id)
    return user
