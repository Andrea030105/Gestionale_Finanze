# import: cosa ti serve? (il modello, il tipo per la data di nascita, Session)
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.modelli import CurrentAccountDB, UserDB
from sqlalchemy.orm import Session


def test_inserisce_e_rilegge_utente(db):

    user = UserDB(
        name="Andrea",
        surname="Gialli",
        date_of_birth=date(
            2005,
            1,
            3,
        ),
        email="andrea@esmpio.com",
        password_hash="$jfafakjfdalkfjaj",
    )
    db.add(user)
    db.commit()
    id = user.id
    with Session(db.get_bind()) as new_db:
        res = new_db.get(UserDB, id)
        assert res.id is not None
        assert res.role == "subscriber"
        assert res.created_at.tzinfo is not None
        assert res.suspended_at is None
        assert res.email == "andrea@esmpio.com"


def test_inserisce_e_rilegge_conto(db):

    oggi_italia = datetime.now(ZoneInfo("Europe/Rome")).date()

    user = UserDB(
        name="Andrea",
        surname="Gialli",
        date_of_birth=date(
            2005,
            1,
            3,
        ),
        email="andrea@esmpio.com",
        password_hash="$jfafakjfdalkfjaj",
    )
    db.add(user)
    db.commit()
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
