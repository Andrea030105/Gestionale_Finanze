from decimal import Decimal

from app.modelli import TransactionDB

LOGIN_PASSWORD = "una-password-lunga-abbastanza"


def register_payload(**changes):
    data = {
        "name": "Mario",
        "surname": "Rossi",
        "email": "Mario.Rossi@Example.it",
        "password": LOGIN_PASSWORD,
        "date_of_birth": "1990-05-20",
        "privacy_accepted": True,
    }
    data.update(changes)
    return data


def find_category(client, name):
    categories = client.get("/categories").json()
    return next(c for c in categories if c["name"] == name)


def transaction_payload(category_id, **changes):
    data = {
        "category_id": category_id,
        "type": "outflows",
        "name": "Supermercato",
        "amount": "-30.00",
        "date": "2026-12-01",
    }
    data.update(changes)
    return data


def add_transaction(db, account, category, amount, day):
    amount = Decimal(amount)
    db.add(
        TransactionDB(
            users_id=account.users_id,
            current_accounts_id=account.id,
            categories_id=category.id,
            type="inflows" if amount > 0 else "outflows",
            name="Movimento di prova",
            amount=amount,
            date=day,
        )
    )


def create_transaction(client, category_name="Spesa", **changes):
    category = find_category(client, category_name)
    response = client.post(
        "/transactions", json=transaction_payload(category["id"], **changes)
    )
    assert response.status_code == 201
    return response.json()
