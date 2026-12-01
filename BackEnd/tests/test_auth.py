from datetime import datetime, timezone

from app.modelli import CategoryDB, CurrentAccountDB, UserDB
from app.sicurezza import COOKIE_NAME, create_access_token
from sqlalchemy import select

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
    assert len(db.scalars(select(CurrentAccountDB)).all()) == 1


def test_register_too_young_rejected(client):
    response = client.post(
        "/auth/register", json=register_payload(date_of_birth="2020-01-01")
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": {
            "code": "validation_error",
            "message": "Devi avere almeno 14 anni",
            "field": "date_of_birth",
        }
    }


def test_register_without_privacy_rejected(client):
    response = client.post(
        "/auth/register", json=register_payload(privacy_accepted=False)
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "privacy_accepted"
    assert (
        response.json()["detail"]["message"]
        == "Devi accettare l'informativa sulla privacy"
    )


def test_register_short_password_rejected(client):
    response = client.post("/auth/register", json=register_payload(password="a" * 14))

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "password"


def test_register_invalid_email_rejected(client):
    response = client.post("/auth/register", json=register_payload(email="mario@"))

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "email"


def test_login_sets_auth_cookie(client):
    client.post("/auth/register", json=register_payload())
    client.cookies.clear()

    response = client.post(
        "/auth/login",
        json={"email": "mario.rossi@example.it", "password": LOGIN_PASSWORD},
    )

    assert response.status_code == 200
    assert response.json()["email"] == "mario.rossi@example.it"
    assert "access_token" in response.cookies


def test_login_email_is_case_insensitive(client):
    client.post("/auth/register", json=register_payload())

    response = client.post(
        "/auth/login",
        json={"email": "  MARIO.Rossi@EXAMPLE.it ", "password": LOGIN_PASSWORD},
    )

    assert response.status_code == 200


def test_login_wrong_password_rejected(client):
    client.post("/auth/register", json=register_payload())

    response = client.post(
        "/auth/login",
        json={
            "email": "mario.rossi@example.it",
            "password": "password-sbagliata-ma-lunga",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "invalid_credentials"


def test_login_unknown_email_same_response_as_wrong_password(client):
    client.post("/auth/register", json=register_payload())

    wrong_password = client.post(
        "/auth/login",
        json={
            "email": "mario.rossi@example.it",
            "password": "password-sbagliata-ma-lunga",
        },
    )
    unknown_email = client.post(
        "/auth/login",
        json={"email": "nessuno@example.it", "password": "password-sbagliata-ma-lunga"},
    )

    assert unknown_email.status_code == 401
    assert unknown_email.json() == wrong_password.json()


def test_me_after_register_returns_user(client):
    client.post("/auth/register", json=register_payload())

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == "mario.rossi@example.it"


def test_me_without_cookie_unauthorized(client):
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"]["code"] == "not_authenticated"


def test_me_with_invalid_token_unauthorized(client):
    client.cookies.set(COOKIE_NAME, "not-a-real-token")

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_with_expired_token_unauthorized(client):
    user_id = client.post("/auth/register", json=register_payload()).json()["id"]
    client.cookies.clear()
    client.cookies.set(COOKIE_NAME, create_access_token(user_id, expire_minutes=-1))

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_after_user_deleted_unauthorized(client, db):
    user_id = client.post("/auth/register", json=register_payload()).json()["id"]
    db.delete(db.get(UserDB, user_id))
    db.commit()

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_me_suspended_user_forbidden(client, db):
    user_id = client.post("/auth/register", json=register_payload()).json()["id"]
    user = db.get(UserDB, user_id)
    user.suspended_at = datetime.now(timezone.utc)
    db.commit()

    response = client.get("/auth/me")

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "account_suspended"


def test_logout_clears_cookie(client):
    client.post("/auth/register", json=register_payload())

    response = client.post("/auth/logout")

    assert response.status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_logout_without_login_ok(client):
    response = client.post("/auth/logout")

    assert response.status_code == 204
