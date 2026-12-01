from datetime import timedelta

from app.schemi import today_rome


def test_get_account_without_login_unauthorized(client):
    response = client.get("/account")

    assert response.status_code == 401


def test_get_account_returns_registered_account(alice_client):
    response = alice_client.get("/account")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Conto principale"
    assert body["account_type"] == "checking"
    assert body["opening_balance"] == "0.00"
    assert body["balance"] == "0.00"
    assert body["iban"] is None


def test_each_user_gets_own_account(alice_client, bob_client):
    alice_account = alice_client.get("/account").json()
    bob_account = bob_client.get("/account").json()

    assert alice_account["id"] != bob_account["id"]


def test_patch_account_without_login_unauthorized(client):
    response = client.patch("/account", json={"name": "Nuovo nome"})

    assert response.status_code == 401


def test_patch_account_changes_only_sent_fields(alice_client):
    response = alice_client.patch("/account", json={"opening_balance": "1000.50"})

    assert response.status_code == 200
    body = response.json()
    assert body["opening_balance"] == "1000.50"
    assert body["balance"] == "1000.50"
    assert body["name"] == "Conto principale"


def test_patch_account_future_opening_date_rejected(alice_client):
    tomorrow = today_rome() + timedelta(days=1)

    response = alice_client.patch(
        "/account", json={"opening_date": tomorrow.isoformat()}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "opening_date"


def test_patch_account_null_name_rejected(alice_client):
    response = alice_client.patch("/account", json={"name": None})

    assert response.status_code == 422
    assert response.json() == {
        "detail": {
            "code": "validation_error",
            "message": "Questo campo non può essere vuoto",
            "field": "name",
        }
    }


def test_patch_account_invalid_amount_has_italian_message(alice_client):
    response = alice_client.patch("/account", json={"opening_balance": "abc"})

    assert response.status_code == 422
    assert (
        response.json()["detail"]["message"]
        == "Inserisci un importo valido, con al massimo 2 decimali"
    )


def test_patch_account_does_not_touch_other_users(alice_client, bob_client):
    alice_client.patch("/account", json={"name": "Conto di Alice"})

    assert bob_client.get("/account").json()["name"] == "Conto principale"
