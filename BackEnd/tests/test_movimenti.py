from datetime import timedelta

from app.schemi import today_rome
from tests.helpers import create_transaction, find_category, transaction_payload


def test_create_transaction_without_login_unauthorized(client):
    response = client.post("/transactions", json=transaction_payload(1))

    assert response.status_code == 401


def test_create_transaction(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.post(
        "/transactions", json=transaction_payload(category["id"])
    )

    assert response.status_code == 201
    body = response.json()
    assert body["category_id"] == category["id"]
    assert body["type"] == "outflows"
    assert body["amount"] == "-30.00"
    assert body["date"] == "2026-12-01"
    assert body["description"] is None


def test_create_transaction_zero_amount_rejected(alice_client):
    category = find_category(alice_client, "Spesa")

    response = alice_client.post(
        "/transactions", json=transaction_payload(category["id"], amount="0")
    )

    assert response.status_code == 422
    assert response.json() == {
        "detail": {
            "code": "validation_error",
            "message": "L'importo non può essere zero",
            "field": "amount",
        }
    }


def test_create_inflow_with_negative_amount_rejected(alice_client):
    category = find_category(alice_client, "Stipendio")

    response = alice_client.post(
        "/transactions", json=transaction_payload(category["id"], type="inflows")
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "amount"


def test_create_transaction_future_date_rejected(alice_client):
    category = find_category(alice_client, "Spesa")
    tomorrow = today_rome() + timedelta(days=1)

    response = alice_client.post(
        "/transactions",
        json=transaction_payload(category["id"], date=tomorrow.isoformat()),
    )

    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "date"


def test_create_transaction_with_other_user_category_rejected(alice_client, bob_client):
    bob_category = find_category(bob_client, "Spesa")

    other_user = alice_client.post(
        "/transactions", json=transaction_payload(bob_category["id"])
    )
    missing = alice_client.post("/transactions", json=transaction_payload(999999))

    assert other_user.status_code == 422
    assert other_user.json()["detail"]["code"] == "category_invalid"
    assert other_user.json() == missing.json()


def test_create_transaction_with_archived_category_rejected(alice_client):
    category = find_category(alice_client, "Spesa")
    alice_client.post(f"/categories/{category['id']}/archive")

    response = alice_client.post(
        "/transactions", json=transaction_payload(category["id"])
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "category_archived"


def test_balance_follows_created_transactions(alice_client):
    today = today_rome().isoformat()
    salary = find_category(alice_client, "Stipendio")
    shopping = find_category(alice_client, "Spesa")

    alice_client.post(
        "/transactions",
        json=transaction_payload(
            salary["id"], type="inflows", name="Stipendio", amount="1000.00", date=today
        ),
    )
    alice_client.post(
        "/transactions", json=transaction_payload(shopping["id"], date=today)
    )

    assert alice_client.get("/account").json()["balance"] == "970.00"


def test_read_transaction_without_login_unauthorized(client):
    response = client.get("/transactions/1")

    assert response.status_code == 401


def test_read_transaction(alice_client):
    created = create_transaction(alice_client)

    response = alice_client.get(f"/transactions/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_read_transaction_of_other_user_not_found(alice_client, bob_client):
    created = create_transaction(alice_client)

    other_user = bob_client.get(f"/transactions/{created['id']}")
    missing = bob_client.get("/transactions/999999")

    assert other_user.status_code == 404
    assert other_user.json()["detail"]["code"] == "transaction_not_found"
    assert other_user.json() == missing.json()


def test_delete_transaction_without_login_unauthorized(client):
    response = client.delete("/transactions/1")

    assert response.status_code == 401


def test_delete_transaction(alice_client):
    created = create_transaction(alice_client)

    response = alice_client.delete(f"/transactions/{created['id']}")

    assert response.status_code == 204
    assert alice_client.get(f"/transactions/{created['id']}").status_code == 404


def test_delete_transaction_of_other_user_not_found(alice_client, bob_client):
    created = create_transaction(alice_client)

    response = bob_client.delete(f"/transactions/{created['id']}")

    assert response.status_code == 404
    assert alice_client.get(f"/transactions/{created['id']}").status_code == 200


def test_update_transaction_without_login_unauthorized(client):
    response = client.put("/transactions/1", json=transaction_payload(1))

    assert response.status_code == 401


def test_update_transaction_replaces_all_fields(alice_client):
    created = create_transaction(alice_client, description="Pane e latte")
    category = find_category(alice_client, "Spesa")

    response = alice_client.put(
        f"/transactions/{created['id']}",
        json=transaction_payload(category["id"], name="Mercato", amount="-45.50"),
    )

    assert response.status_code == 200
    body = alice_client.get(f"/transactions/{created['id']}").json()
    assert body["name"] == "Mercato"
    assert body["amount"] == "-45.50"
    assert body["description"] is None


def test_update_transaction_keeps_its_archived_category(alice_client):
    created = create_transaction(alice_client)
    category = find_category(alice_client, "Spesa")
    alice_client.post(f"/categories/{category['id']}/archive")

    response = alice_client.put(
        f"/transactions/{created['id']}",
        json=transaction_payload(category["id"], amount="-12.00"),
    )

    assert response.status_code == 200
    assert response.json()["amount"] == "-12.00"


def test_update_transaction_to_other_archived_category_rejected(alice_client):
    created = create_transaction(alice_client)
    home = find_category(alice_client, "Casa")
    alice_client.post(f"/categories/{home['id']}/archive")

    response = alice_client.put(
        f"/transactions/{created['id']}", json=transaction_payload(home["id"])
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "category_archived"


def test_update_transaction_to_other_user_category_rejected(alice_client, bob_client):
    created = create_transaction(alice_client)
    bob_category = find_category(bob_client, "Spesa")

    response = alice_client.put(
        f"/transactions/{created['id']}", json=transaction_payload(bob_category["id"])
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "category_invalid"


def test_update_transaction_of_other_user_not_found(alice_client, bob_client):
    created = create_transaction(alice_client)

    response = bob_client.put(
        f"/transactions/{created['id']}",
        json=transaction_payload(created["category_id"], name="Rubato"),
    )

    assert response.status_code == 404
    assert alice_client.get(f"/transactions/{created['id']}").json() == created


def amounts(response):
    return [item["amount"] for item in response.json()["items"]]


def test_list_transactions_without_login_unauthorized(client):
    response = client.get("/transactions")

    assert response.status_code == 401


def test_list_transactions_empty(alice_client):
    response = alice_client.get("/transactions")

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "count": 0,
        "totals": {"inflows": "0.00", "outflows": "0.00", "net": "0.00"},
    }


def test_list_transactions_shows_only_own(alice_client, bob_client):
    create_transaction(alice_client)

    response = bob_client.get("/transactions")

    assert response.json()["count"] == 0
    assert response.json()["items"] == []


def test_list_transactions_combined_filters(alice_client):
    shopping = find_category(alice_client, "Spesa")
    create_transaction(alice_client, amount="-30.00", date="2026-11-10")
    create_transaction(alice_client, amount="-20.00", date="2026-12-01")
    create_transaction(alice_client, "Casa", amount="-500.00", date="2026-11-05")
    create_transaction(
        alice_client, "Stipendio", type="inflows", amount="1000.00", date="2026-11-27"
    )

    response = alice_client.get(
        "/transactions",
        params={
            "date_from": "2026-11-01",
            "date_to": "2026-11-30",
            "type": "outflows",
            "category_id": shopping["id"],
        },
    )

    assert amounts(response) == ["-30.00"]
    assert response.json()["count"] == 1


def test_list_transactions_many_categories(alice_client):
    shopping = find_category(alice_client, "Spesa")
    home = find_category(alice_client, "Casa")
    create_transaction(alice_client, amount="-30.00", date="2026-11-10")
    create_transaction(alice_client, "Casa", amount="-500.00", date="2026-11-05")
    create_transaction(alice_client, "Bollette", amount="-80.00", date="2026-11-20")

    response = alice_client.get(
        "/transactions", params={"category_id": [shopping["id"], home["id"]]}
    )

    assert amounts(response) == ["-30.00", "-500.00"]


def test_list_transactions_totals_ignore_pagination(alice_client):
    create_transaction(alice_client, amount="-10.00", date="2026-11-01")
    create_transaction(alice_client, amount="-20.00", date="2026-11-02")
    create_transaction(alice_client, amount="-30.00", date="2026-11-03")

    first_page = alice_client.get("/transactions", params={"limit": 2})
    second_page = alice_client.get("/transactions", params={"limit": 2, "offset": 2})

    assert amounts(first_page) == ["-30.00", "-20.00"]
    assert amounts(second_page) == ["-10.00"]
    for page in (first_page, second_page):
        assert page.json()["count"] == 3
        assert page.json()["totals"]["outflows"] == "-60.00"


def test_list_transactions_keeps_archived_category_rows(alice_client):
    create_transaction(alice_client)
    category = find_category(alice_client, "Spesa")
    alice_client.post(f"/categories/{category['id']}/archive")

    response = alice_client.get("/transactions")

    assert response.json()["count"] == 1


def test_list_transactions_inverted_dates_rejected(alice_client):
    response = alice_client.get(
        "/transactions",
        params={"date_from": "2026-12-31", "date_to": "2026-12-01"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_date_range"
    assert response.json()["detail"]["field"] == "date_to"


def test_list_transactions_filter_by_name(alice_client):
    create_transaction(alice_client, amount="-30.00", date="2026-11-10")
    create_transaction(
        alice_client,
        "Stipendio",
        type="inflows",
        name="Stipendio",
        amount="1000.00",
        date="2026-11-27",
    )

    response = alice_client.get("/transactions", params={"name": "MERCATO"})

    assert amounts(response) == ["-30.00"]
    assert response.json()["count"] == 1
    assert response.json()["totals"] == {
        "inflows": "0.00",
        "outflows": "-30.00",
        "net": "-30.00",
    }
