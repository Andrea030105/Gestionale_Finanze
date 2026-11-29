from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from app.modelli import CategoryDB, CurrentAccountDB, TransactionDB, UserDB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_insert_and_read_user(db, user):
    id = user.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(UserDB, id)
        assert res.id is not None
        assert res.role == "subscriber"
        assert res.created_at.tzinfo is not None
        assert res.suspended_at is None
        assert res.email == "andrea@esmpio.com"


def test_insert_and_read_account(db, user):
    today_rome = datetime.now(ZoneInfo("Europe/Rome")).date()

    account = CurrentAccountDB(users_id=user.id, name="Conto Test")
    db.add(account)
    db.commit()
    id = account.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(CurrentAccountDB, id)
        assert res.account_type == "checking"
        assert isinstance(res.opening_balance, Decimal)
        assert res.opening_balance == 0
        assert res.opening_date == today_rome
        assert res.iban is None
        assert res.bic is None


def test_insert_and_read_category(db, user):
    category = CategoryDB(users_id=user.id, name="Home")
    db.add(category)
    db.commit()
    id = category.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(CategoryDB, id)
        assert res.archived_at is None
        assert res.badge_color == "blue"
        assert res.is_default is False


def test_category_same_name_rejected(db, user):
    category = CategoryDB(users_id=user.id, name="Home")
    db.add(category)
    db.commit()
    category_lower_name = CategoryDB(users_id=user.id, name="home")
    db.add(category_lower_name)
    with pytest.raises(IntegrityError) as error:
        db.commit()
    assert error.value.orig.diag.constraint_name == "uq_categories_users_id_name"


def test_insert_and_read_transaction(db, user, account, category):
    transaction = TransactionDB(
        users_id=user.id,
        current_accounts_id=account.id,
        categories_id=category.id,
        amount=Decimal("-12.50"),
        type="outflows",
        name="gelato",
        date=date(2026, 10, 1),
    )
    db.add(transaction)
    db.commit()
    id = transaction.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(TransactionDB, id)
        assert isinstance(res.amount, Decimal)
        assert res.amount == Decimal("-12.50")
        assert res.date == date(2026, 10, 1)


def test_transaction_zero_amount_rejected(db, user, account, category):
    transaction = TransactionDB(
        users_id=user.id,
        current_accounts_id=account.id,
        categories_id=category.id,
        amount=Decimal("0"),
        type="outflows",
        name="gelato",
        date=date(2026, 10, 1),
    )
    db.add(transaction)
    with pytest.raises(IntegrityError) as error:
        db.commit()
    assert error.value.orig.diag.constraint_name == "ck_transactions_type_amount"
