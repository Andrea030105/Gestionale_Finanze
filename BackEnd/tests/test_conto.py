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
