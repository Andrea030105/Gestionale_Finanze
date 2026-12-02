from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import Date, cast, exists, func, literal_column, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import TransactionDB, UserDB
from app.rotte.conto import get_user_account
from app.rotte.movimenti import check_date_range
from app.schemi import DashboardOut
from app.servizi.filtri import or_zero, transaction_conditions
from app.servizi.saldo import get_balance

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def get_monthly(db: Session, conditions: list) -> list[dict]:
    month = cast(func.date_trunc(literal_column("'month'"), TransactionDB.date), Date)
    rows = db.execute(
        select(
            month,
            func.sum(TransactionDB.amount).filter(TransactionDB.type == "inflows"),
            -func.sum(TransactionDB.amount).filter(TransactionDB.type == "outflows"),
        )
        .where(*conditions)
        .group_by(month)
        .order_by(month)
    ).all()
    return [
        {
            "month": row_month.strftime("%Y-%m"),
            "inflows": or_zero(inflows),
            "outflows": or_zero(outflows),
        }
        for row_month, inflows, outflows in rows
    ]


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
    conditions = transaction_conditions(user, date_from, date_to)
    return {
        "has_data": has_data,
        "balance_now": get_balance(db, account),
        "monthly": get_monthly(db, conditions),
    }
