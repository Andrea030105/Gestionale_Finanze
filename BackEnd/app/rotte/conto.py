from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import CurrentAccountDB, UserDB
from app.schemi import AccountOut, AccountUpdate
from app.servizi.saldo import get_balance

router = APIRouter(prefix="/account", tags=["account"])


def get_user_account(db: Session, user: UserDB) -> CurrentAccountDB:
    return db.scalars(
        select(CurrentAccountDB).where(CurrentAccountDB.users_id == user.id)
    ).one()


def build_account_out(db: Session, account: CurrentAccountDB) -> AccountOut:
    return AccountOut(
        id=account.id,
        name=account.name,
        account_type=account.account_type,
        opening_balance=account.opening_balance,
        opening_date=account.opening_date,
        iban=account.iban,
        bic=account.bic,
        balance=get_balance(db, account),
    )


@router.get("", response_model=AccountOut)
def read_account(
    user: UserDB = Depends(get_current_user), db: Session = Depends(get_db)
):
    account = get_user_account(db, user)
    return build_account_out(db, account)


@router.patch("", response_model=AccountOut)
def update_account(
    data: AccountUpdate,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = get_user_account(db, user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(account, field, value)
    db.commit()
    return build_account_out(db, account)
