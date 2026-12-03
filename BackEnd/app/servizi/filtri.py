from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modelli import TransactionDB, UserDB

ZERO = Decimal("0.00")


def transaction_conditions(
    user: UserDB,
    date_from: date | None = None,
    date_to: date | None = None,
    transaction_type: str | None = None,
    category_ids: list[int] | None = None,
    name: str | None = None,
) -> list:
    conditions = [TransactionDB.users_id == user.id]
    if date_from is not None:
        conditions.append(TransactionDB.date >= date_from)
    if date_to is not None:
        conditions.append(TransactionDB.date <= date_to)
    if transaction_type is not None:
        conditions.append(TransactionDB.type == transaction_type)
    if category_ids:
        conditions.append(TransactionDB.categories_id.in_(category_ids))
    if name:
        conditions.append(TransactionDB.name.ilike(f"%{name}%"))
    return conditions


def or_zero(value: Decimal | None) -> Decimal:
    if value is None:
        return ZERO
    return value


def get_totals(db: Session, conditions: list) -> dict:
    inflows, outflows = db.execute(
        select(
            func.sum(TransactionDB.amount).filter(TransactionDB.type == "inflows"),
            func.sum(TransactionDB.amount).filter(TransactionDB.type == "outflows"),
        ).where(*conditions)
    ).one()
    inflows = or_zero(inflows)
    outflows = or_zero(outflows)
    return {"inflows": inflows, "outflows": outflows, "net": inflows + outflows}
