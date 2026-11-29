def test_health_check(client):
    res = client.get("/salute")
    assert res.status_code == 200
    assert res.json() == {"stato": "ok"}
