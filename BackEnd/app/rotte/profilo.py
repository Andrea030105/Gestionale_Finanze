from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import UserDB
from app.rotte.auth import clear_auth_cookie
from app.schemi import AccountDeletionIn
from app.sicurezza import verify_password

router = APIRouter(prefix="/me", tags=["profile"])


@router.delete("", status_code=204)
def delete_account(
    data: AccountDeletionIn,
    response: Response,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=403,
            detail={
                "code": "wrong_password",
                "message": "La password non è corretta",
                "field": "password",
            },
        )
    db.delete(user)
    db.commit()
    clear_auth_cookie(response)
