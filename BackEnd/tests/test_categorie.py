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


def find_category(client, name):
    categories = client.get("/categories").json()
    return next(c for c in categories if c["name"] == name)


def test_update_category_without_login_unauthorized(client):
    response = client.patch("/categories/1", json={"name": "Nuovo"})

    assert response.status_code == 401


def test_update_category_renames_and_recolors(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.patch(
        f"/categories/{category['id']}",
        json={"name": "Supermercato", "badge_color": "lime"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Supermercato"
    assert response.json()["badge_color"] == "lime"


def test_update_category_unknown_color_rejected(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.patch(
        f"/categories/{category['id']}", json={"badge_color": "slate"}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "badge_color"


def test_update_category_name_taken_conflict(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.patch(
        f"/categories/{category['id']}", json={"name": "casa"}
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "category_name_taken"


def test_update_category_of_other_user_not_found(alice_client, bob_client):
    alice_category = find_category(alice_client, "Spesa")

    response = bob_client.patch(
        f"/categories/{alice_category['id']}", json={"name": "Rubata"}
    )

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "category_not_found"
    assert find_category(alice_client, "Spesa")["id"] == alice_category["id"]


def test_update_category_other_user_same_response_as_missing(alice_client, bob_client):
    alice_category = find_category(alice_client, "Spesa")

    other_user = bob_client.patch(
        f"/categories/{alice_category['id']}", json={"name": "X"}
    )
    missing = bob_client.patch("/categories/999999", json={"name": "X"})

    assert other_user.json() == missing.json()


def test_archive_category_hides_it_from_default_list(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.post(f"/categories/{category['id']}/archive")

    assert response.status_code == 200
    assert response.json()["archived_at"] is not None
    active_names = [c["name"] for c in alice_client.get("/categories").json()]
    all_names = [
        c["name"] for c in alice_client.get("/categories?include_archived=true").json()
    ]
    assert "Spesa" not in active_names
    assert "Spesa" in all_names


def test_archive_default_category_conflict(alice_client):
    category = find_category(alice_client, "Altro")

    response = alice_client.post(f"/categories/{category['id']}/archive")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "default_category_locked"


def test_archive_twice_keeps_first_date(alice_client):
    category = find_category(alice_client, "Spesa")
    url = f"/categories/{category['id']}/archive"

    first = alice_client.post(url).json()["archived_at"]
    second = alice_client.post(url)

    assert second.status_code == 200
    assert second.json()["archived_at"] == first


def test_restore_category_brings_it_back(alice_client):
    category = find_category(alice_client, "Spesa")
    alice_client.post(f"/categories/{category['id']}/archive")

    response = alice_client.post(f"/categories/{category['id']}/restore")

    assert response.status_code == 200
    assert response.json()["archived_at"] is None
    assert find_category(alice_client, "Spesa")["id"] == category["id"]


def test_restore_active_category_changes_nothing(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.post(f"/categories/{category['id']}/restore")

    assert response.status_code == 200
    assert response.json()["archived_at"] is None


def test_archive_category_of_other_user_not_found(alice_client, bob_client):
    alice_category = find_category(alice_client, "Spesa")

    response = bob_client.post(f"/categories/{alice_category['id']}/archive")

    assert response.status_code == 404
    assert find_category(alice_client, "Spesa")["archived_at"] is None


def test_create_category_without_login_unauthorized(client):
    response = client.post("/categories", json={"name": "Palestra"})

    assert response.status_code == 401


def test_create_category(alice_client):
    response = alice_client.post("/categories", json={"name": "  Palestra  "})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Palestra"
    assert body["badge_color"] == "blue"
    assert body["is_default"] is False
    assert body["archived_at"] is None


def test_create_category_ignores_is_default(alice_client):
    response = alice_client.post(
        "/categories", json={"name": "Palestra", "is_default": True}
    )

    assert response.status_code == 201
    assert response.json()["is_default"] is False


def test_create_category_active_name_taken(alice_client):
    response = alice_client.post("/categories", json={"name": "spesa"})

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "category_name_taken"


def test_create_category_archived_name_proposes_restore(alice_client):
    category = find_category(alice_client, "Spesa")
    alice_client.post(f"/categories/{category['id']}/archive")

    response = alice_client.post("/categories", json={"name": "SPESA"})

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "category_archived_exists"
    assert response.json()["detail"]["category_id"] == category["id"]


def test_same_category_name_allowed_for_different_users(alice_client, bob_client):
    alice_response = alice_client.post("/categories", json={"name": "Palestra"})
    bob_response = bob_client.post("/categories", json={"name": "Palestra"})

    assert alice_response.status_code == 201
    assert bob_response.status_code == 201
