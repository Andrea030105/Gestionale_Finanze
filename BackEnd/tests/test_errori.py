import json
from datetime import date
from decimal import Decimal

import pytest
from app.errori import integrity_error_handler
from app.main import app
from app.modelli import TransactionDB, UserDB
from sqlalchemy.exc import IntegrityError


def test_known_constraint_translated(db, user, account, category):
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
    res = integrity_error_handler(
        None,
        error.value,
    )
    assert res.status_code == 422
    assert json.loads(res.body) == {
        "detail": {
            "code": "type_amount_mismatch",
            "message": "Le entrate devono avere un importo positivo, le uscite negativo, e l'importo non può essere zero",
            "field": "amount",
        }
    }


def test_unknown_constraint_returns_500(db):
    user = UserDB(
        name="Andrea",
        surname="Gialli",
        date_of_birth=date(1970, 1, 3),
        email="marco@pippo.com",
        password_hash="jfafakjfdalkfjaj",
    )
    db.add(user)
    with pytest.raises(IntegrityError) as error:
        db.commit()
    res = integrity_error_handler(
        None,
        error.value,
    )
    assert res.status_code == 500
    assert json.loads(res.body)["detail"]["code"] == "internal_error"


def test_integrity_handler_registered():
    assert app.exception_handlers[IntegrityError] is integrity_error_handler
