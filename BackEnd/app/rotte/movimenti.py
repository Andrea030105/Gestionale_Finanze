from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dipendenze import get_current_user
from app.modelli import CategoryDB, TransactionDB, UserDB
from app.rotte.conto import get_user_account
from app.schemi import (
    TransactionIn,
    TransactionListOut,
    TransactionOut,
    TransactionType,
)
from app.servizi.filtri import get_totals, transaction_conditions

router = APIRouter(prefix="/transactions", tags=["transactions"])


def category_error(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=422,
        detail={"code": code, "message": message, "field": "category_id"},
    )


def get_active_category(db: Session, user: UserDB, category_id: int) -> CategoryDB:
    category = db.scalars(
        select(CategoryDB).where(
            CategoryDB.users_id == user.id,
            CategoryDB.id == category_id,
        )
    ).one_or_none()
    if category is None:
        raise category_error("category_invalid", "La categoria scelta non esiste")
    if category.archived_at is not None:
        raise category_error(
            "category_archived",
            "La categoria scelta è archiviata: riattivala o scegline un'altra",
        )
    return category


def get_user_transaction(
    db: Session, user: UserDB, transaction_id: int
) -> TransactionDB:
    transaction = db.scalars(
        select(TransactionDB).where(
            TransactionDB.users_id == user.id,
            TransactionDB.id == transaction_id,
        )
    ).one_or_none()
    if transaction is None:
        raise HTTPException(
            status_code=404,
            detail={
                "code": "transaction_not_found",
                "message": "Movimento non trovato",
                "field": None,
            },
        )
    return transaction


def check_date_range(date_from: date | None, date_to: date | None) -> None:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "invalid_date_range",
                "message": "La data di fine non può essere prima della data di inizio",
                "field": "date_to",
            },
        )


@router.post("", status_code=201, response_model=TransactionOut)
def create_transaction(
    data: TransactionIn,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_active_category(db, user, data.category_id)
    account = get_user_account(db, user)
    transaction = TransactionDB(
        users_id=user.id,
        current_accounts_id=account.id,
        categories_id=data.category_id,
        type=data.type,
        name=data.name,
        description=data.description,
        amount=data.amount,
        date=data.date,
    )
    db.add(transaction)
    db.commit()
    return transaction


@router.get("/{transaction_id}", response_model=TransactionOut)
def read_transaction(
    transaction_id: int,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_transaction(db, user, transaction_id)


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(
    transaction_id: int,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = get_user_transaction(db, user, transaction_id)
    db.delete(transaction)
    db.commit()


@router.put("/{transaction_id}", response_model=TransactionOut)
def update_transaction(
    transaction_id: int,
    data: TransactionIn,
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transaction = get_user_transaction(db, user, transaction_id)
    if data.category_id != transaction.categories_id:
        get_active_category(db, user, data.category_id)
    transaction.categories_id = data.category_id
    transaction.type = data.type
    transaction.name = data.name
    transaction.description = data.description
    transaction.amount = data.amount
    transaction.date = data.date
    db.commit()
    return transaction


@router.get("", response_model=TransactionListOut)
def list_transactions(
    date_from: date | None = None,
    date_to: date | None = None,
    transaction_type: TransactionType | None = Query(None, alias="type"),
    category_id: list[int] | None = Query(None),
    name: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    check_date_range(date_from, date_to)
    conditions = transaction_conditions(
        user, date_from, date_to, transaction_type, category_id, name
    )
    items = db.scalars(
        select(TransactionDB)
        .where(*conditions)
        .order_by(TransactionDB.date.desc(), TransactionDB.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    count = db.scalar(
        select(func.count()).select_from(TransactionDB).where(*conditions)
    )
    return {"items": items, "count": count, "totals": get_totals(db, conditions)}
