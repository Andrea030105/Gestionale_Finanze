from datetime import date
from decimal import Decimal

from app.modelli import CategoryDB, TransactionDB
from app.servizi.filtri import get_totals, transaction_conditions
from sqlalchemy import select
from tests.helpers import add_transaction


def filtered(db, user, **filters):
    return db.scalars(
        select(TransactionDB).where(*transaction_conditions(user, **filters))
    ).all()


def test_date_filters_include_both_ends(db, user, account, category):
    add_transaction(db, account, category, "-10.00", date(2026, 10, 31))
    add_transaction(db, account, category, "-20.00", date(2026, 11, 1))
    add_transaction(db, account, category, "-30.00", date(2026, 11, 30))
    add_transaction(db, account, category, "-40.00", date(2026, 12, 1))
    db.commit()

    rows = filtered(db, user, date_from=date(2026, 11, 1), date_to=date(2026, 11, 30))

    assert sorted(row.amount for row in rows) == [Decimal("-30.00"), Decimal("-20.00")]


def test_type_filter(db, user, account, category):
    add_transaction(db, account, category, "500.00", date(2026, 11, 1))
    add_transaction(db, account, category, "-20.00", date(2026, 11, 2))
    db.commit()

    rows = filtered(db, user, transaction_type="inflows")

    assert [row.amount for row in rows] == [Decimal("500.00")]


def test_category_filter_accepts_many_categories(db, user, account, category):
    home = CategoryDB(users_id=user.id, name="Casa")
    gym = CategoryDB(users_id=user.id, name="Palestra")
    db.add_all([home, gym])
    db.commit()
    add_transaction(db, account, category, "-10.00", date(2026, 11, 1))
    add_transaction(db, account, home, "-20.00", date(2026, 11, 2))
    add_transaction(db, account, gym, "-30.00", date(2026, 11, 3))
    db.commit()

    rows = filtered(db, user, category_ids=[category.id, gym.id])

    assert sorted(row.amount for row in rows) == [Decimal("-30.00"), Decimal("-10.00")]


def test_totals_follow_the_same_filters(db, user, account, category):
    add_transaction(db, account, category, "2400.00", date(2026, 11, 1))
    add_transaction(db, account, category, "-1830.50", date(2026, 11, 15))
    add_transaction(db, account, category, "-99.00", date(2026, 12, 1))
    db.commit()

    conditions = transaction_conditions(
        user, date_from=date(2026, 11, 1), date_to=date(2026, 11, 30)
    )

    assert get_totals(db, conditions) == {
        "inflows": Decimal("2400.00"),
        "outflows": Decimal("-1830.50"),
        "net": Decimal("569.50"),
    }


def test_totals_without_transactions_are_zero(db, user):
    totals = get_totals(db, transaction_conditions(user))

    assert totals == {"inflows": 0, "outflows": 0, "net": 0}
    assert str(totals["net"]) == "0.00"
