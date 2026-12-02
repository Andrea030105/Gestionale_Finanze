from app.modelli import AccountDeletionDB, CategoryDB, CurrentAccountDB, TransactionDB
from app.sicurezza import COOKIE_NAME
from sqlalchemy import select
from tests.helpers import LOGIN_PASSWORD, create_transaction


def delete_account(client, **changes):
    data = {"password": LOGIN_PASSWORD}
    data.update(changes)
    return client.request("DELETE", "/me", json=data)


def test_delete_account_without_login_unauthorized(client):
    response = delete_account(client)

    assert response.status_code == 401


def test_delete_account(alice_client):
    response = delete_account(alice_client)

    assert response.status_code == 204
    assert alice_client.get("/auth/me").status_code == 401


def test_old_token_after_delete_unauthorized(alice_client):
    token = alice_client.cookies.get(COOKIE_NAME)
    delete_account(alice_client)

    alice_client.cookies.set(COOKIE_NAME, token)
    response = alice_client.get("/auth/me")

    assert response.status_code == 401


def test_delete_account_wrong_password_forbidden(alice_client):
    response = delete_account(alice_client, password="una-password-sbagliata-lunga")

    assert response.status_code == 403
    assert response.json() == {
        "detail": {
            "code": "wrong_password",
            "message": "La password non è corretta",
            "field": "password",
        }
    }
    assert alice_client.get("/auth/me").status_code == 200


def test_delete_account_removes_all_user_data(alice_client, bob_client, client_db):
    create_transaction(alice_client)
    alice_id = alice_client.get("/auth/me").json()["id"]
    bob_id = bob_client.get("/auth/me").json()["id"]

    response = delete_account(alice_client)

    assert response.status_code == 204
    deletion = client_db.scalars(select(AccountDeletionDB)).one()
    assert deletion.transactions_count == 1
    assert deletion.reason is None
    for model in (CurrentAccountDB, CategoryDB, TransactionDB):
        rows = client_db.scalars(select(model).where(model.users_id == alice_id))
        assert rows.all() == []
    bob_categories = client_db.scalars(
        select(CategoryDB).where(CategoryDB.users_id == bob_id)
    )
    assert len(bob_categories.all()) == 8
