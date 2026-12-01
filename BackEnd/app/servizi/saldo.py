from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelli import CurrentAccountDB, TransactionDB


def get_balance(db: Session, account: CurrentAccountDB) -> Decimal:
    total = db.scalar(
        select(func.coalesce(func.sum(TransactionDB.amount), 0)).where(
            TransactionDB.current_accounts_id == account.id,
            TransactionDB.date >= account.opening_date,
        )
    )
    return account.opening_balance + total
