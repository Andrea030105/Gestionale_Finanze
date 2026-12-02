from app.sicurezza import COOKIE_NAME
from tests.helpers import LOGIN_PASSWORD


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


def test_delete_account_invalid_reason_rejected(alice_client):
    response = delete_account(alice_client, reason="boring")

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "reason"
    assert alice_client.get("/auth/me").status_code == 200
