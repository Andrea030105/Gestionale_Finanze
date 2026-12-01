from datetime import date
from decimal import Decimal

from app.servizi.saldo import get_balance
from tests.helpers import add_transaction


def test_balance_counts_transactions_from_opening_date(db, account, category):
    account.opening_balance = Decimal("1000.00")
    account.opening_date = date(2026, 11, 1)
    add_transaction(db, account, category, "-100.00", date(2026, 10, 15))
    add_transaction(db, account, category, "500.00", date(2026, 11, 1))
    add_transaction(db, account, category, "-50.00", date(2026, 11, 20))
    db.commit()

    assert get_balance(db, account) == Decimal("1450.00")


def test_balance_without_transactions_is_opening_balance(db, account):
    account.opening_balance = Decimal("250.00")
    db.commit()

    assert get_balance(db, account) == Decimal("250.00")
