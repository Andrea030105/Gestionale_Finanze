from app.modelli import CategoryDB, CurrentAccountDB, UserDB
from sqlalchemy import select


def register_payload(**changes):
    data = {
        "name": "Mario",
        "surname": "Rossi",
        "email": "Mario.Rossi@Example.it",
        "password": "una-password-lunga-abbastanza",
        "date_of_birth": "1990-05-20",
        "privacy_accepted": True,
    }
    data.update(changes)
    return data


def test_register_creates_user_account_and_categories(client, db):
    response = client.post("/auth/register", json=register_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "mario.rossi@example.it"
    assert "password_hash" not in body

    user = db.scalars(select(UserDB)).one()
    assert user.password_hash.startswith("$argon2")

    accounts = db.scalars(select(CurrentAccountDB)).all()
    categories = db.scalars(select(CategoryDB)).all()
    assert len(accounts) == 1
    assert len(categories) == 8
    assert sum(category.is_default for category in categories) == 1


def test_register_sets_auth_cookie(client):
    response = client.post("/auth/register", json=register_payload())

    assert "access_token" in response.cookies


def test_register_duplicate_email_conflict(client, db):
    client.post("/auth/register", json=register_payload())
    response = client.post(
        "/auth/register", json=register_payload(email="MARIO.ROSSI@example.it")
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "email_taken"
    # la seconda registrazione è stata annullata per intero: niente conto in più
    assert len(db.scalars(select(CurrentAccountDB)).all()) == 1


def test_register_too_young_rejected(client):
    response = client.post(
        "/auth/register", json=register_payload(date_of_birth="2020-01-01")
    )

    assert response.status_code == 422


def test_register_without_privacy_rejected(client):
    response = client.post(
        "/auth/register", json=register_payload(privacy_accepted=False)
    )

    assert response.status_code == 422
