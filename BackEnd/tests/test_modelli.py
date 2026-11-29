# import: cosa ti serve? (il modello, il tipo per la data di nascita, Session)
from datetime import date

from app.modelli import UserDB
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
