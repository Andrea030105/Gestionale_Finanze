def test_list_categories_without_login_unauthorized(client):
    response = client.get("/categories")

    assert response.status_code == 401


def test_list_categories_returns_default_categories(alice_client):
    response = alice_client.get("/categories")

    assert response.status_code == 200
    categories = response.json()
    assert len(categories) == 8
    assert [c["name"] for c in categories if c["is_default"]] == ["Altro"]


def test_list_categories_shows_only_own_categories(alice_client, bob_client):
    alice_ids = {c["id"] for c in alice_client.get("/categories").json()}
    bob_ids = {c["id"] for c in bob_client.get("/categories").json()}

    assert len(alice_ids) == 8
    assert alice_ids.isdisjoint(bob_ids)
