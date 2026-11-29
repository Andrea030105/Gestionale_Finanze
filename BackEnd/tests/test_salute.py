def test_salute(client):
    res = client.get("/salute")
    assert res.status_code == 200
    assert res.json() == {"stato": "ok"}
