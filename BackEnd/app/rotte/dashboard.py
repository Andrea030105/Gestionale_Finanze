from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import UserDB
from app.rotte.conto import get_user_account
from app.rotte.movimenti import check_date_range
from app.schemi import DashboardOut
from app.servizi.filtri import transaction_conditions
from app.servizi.saldo import get_balance

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardOut)
def read_dashboard(
    date_from: date | None = None,
    date_to: date | None = None,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_date_range(date_from, date_to)
    account = get_user_account(db, user)
    has_data = db.scalar(select(exists().where(*transaction_conditions(user))))
    return {
        "has_data": has_data,
        "balance_now": get_balance(db, account),
        "monthly": [],
        "by_category": [],
        "balance_history": [],
    }
