from app.schemi import today_rome
from tests.helpers import create_transaction


def test_dashboard_without_login_unauthorized(client):
    response = client.get("/dashboard")

    assert response.status_code == 401


def test_dashboard_new_user_has_no_data(alice_client, bob_client):
    create_transaction(alice_client)

    response = bob_client.get("/dashboard")

    assert response.status_code == 200
    assert response.json() == {
        "has_data": False,
        "balance_now": "0.00",
        "monthly": [],
        "by_category": [],
        "balance_history": [],
    }


def test_dashboard_has_data_after_first_transaction(alice_client):
    create_transaction(alice_client, date=today_rome().isoformat())

    body = alice_client.get("/dashboard").json()

    assert body["has_data"] is True
    assert body["balance_now"] == "-30.00"


def test_dashboard_inverted_dates_rejected(alice_client):
    response = alice_client.get(
        "/dashboard", params={"date_from": "2026-12-31", "date_to": "2026-12-01"}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_date_range"
