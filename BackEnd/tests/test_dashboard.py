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


from decimal import Decimal


def create_mario_data(client):
    client.patch(
        "/account", json={"opening_balance": "1000.00", "opening_date": "2026-12-01"}
    )
    create_transaction(client, amount="-100.00", date="2026-09-15")
    create_transaction(
        client, "Stipendio", type="inflows", amount="500.00", date="2026-10-01"
    )
    create_transaction(client, amount="-200.00", date="2026-11-30")
    create_transaction(client, amount="-50.00", date="2026-12-01")


def test_dashboard_mario_monthly(alice_client):
    create_mario_data(alice_client)

    body = alice_client.get("/dashboard").json()

    assert body["balance_now"] == "950.00"
    assert body["monthly"] == [
        {"month": "2026-09", "inflows": "0.00", "outflows": "100.00"},
        {"month": "2026-10", "inflows": "500.00", "outflows": "0.00"},
        {"month": "2026-11", "inflows": "0.00", "outflows": "200.00"},
        {"month": "2026-12", "inflows": "0.00", "outflows": "50.00"},
    ]


def test_dashboard_monthly_matches_transaction_totals(alice_client):
    create_mario_data(alice_client)
    period = {"date_from": "2026-10-01", "date_to": "2026-11-30"}

    monthly = alice_client.get("/dashboard", params=period).json()["monthly"]
    totals = alice_client.get("/transactions", params=period).json()["totals"]

    assert [row["month"] for row in monthly] == ["2026-10", "2026-11"]
    assert sum(Decimal(row["inflows"]) for row in monthly) == Decimal(totals["inflows"])
    assert sum(Decimal(row["outflows"]) for row in monthly) == -Decimal(
        totals["outflows"]
    )
