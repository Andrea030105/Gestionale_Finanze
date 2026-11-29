# import: cosa ti serve? (il modello, il tipo per la data di nascita, Session)
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from app.modelli import CategoryDB, CurrentAccountDB, UserDB
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def test_inserisce_e_rilegge_utente(db, user):

    id = user.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(UserDB, id)
        assert res.id is not None
        assert res.role == "subscriber"
        assert res.created_at.tzinfo is not None
        assert res.suspended_at is None
        assert res.email == "andrea@esmpio.com"


def test_inserisce_e_rilegge_conto(db, user):

    oggi_italia = datetime.now(ZoneInfo("Europe/Rome")).date()

    account = CurrentAccountDB(users_id=user.id, name="Conto Test")
    db.add(account)
    db.commit()
    id = account.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(CurrentAccountDB, id)
        assert res.account_type == "checking"
        assert isinstance(res.opening_balance, Decimal)
        assert res.opening_balance == 0
        assert res.opening_date == oggi_italia
        assert res.iban is None
        assert res.bic is None


def test_inserisce_e_rilegge_categoria(db, user):
    category = CategoryDB(users_id=user.id, name="Home")
    db.add(category)
    db.commit()
    id = category.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(CategoryDB, id)
        assert res.archived_at is None
        assert res.badge_color == "blue"
        assert res.is_default is False


def test_categoria_stesso_nome_rifiutata(db, user):
    category = CategoryDB(users_id=user.id, name="Home")
    db.add(category)
    db.commit()
    category_lower_name = CategoryDB(users_id=user.id, name="home")
    db.add(category_lower_name)
    with pytest.raises(IntegrityError) as error:
        db.commit()
    assert error.value.orig.diag.constraint_name == "uq_categories_users_id_name"
