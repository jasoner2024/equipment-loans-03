import pytest

from loanbook.app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


def borrow(client, **changes):
    body = {"item_id": "CAM-01", "borrower": "alice", "start": "2026-12-01", "days": 7}
    body.update(changes)
    return client.post("/loans", json=body)


def test_health_and_version(client, monkeypatch):
    assert client.get("/health").get_json() == {"status": "UP"}
    monkeypatch.setenv("APP_VERSION", "abc123")
    assert client.get("/version").get_json() == {"version": "abc123"}


def test_items(client):
    assert len(client.get("/items").get_json()) == 7
    assert len(client.get("/items?lab=UTWN").get_json()) == 2


def test_borrow_and_list(client):
    response = borrow(client)
    assert response.status_code == 201
    assert response.get_json()["due"] == "2026-12-08"
    assert len(client.get("/loans?borrower=alice").get_json()) == 1
    assert client.get("/loans?borrower=bala").get_json() == []


def test_borrow_errors(client):
    assert client.post("/loans", data="x").status_code == 400
    assert borrow(client, item_id="NOPE").status_code == 404
    assert borrow(client, start="tomorrow").status_code == 400
    assert borrow(client, days=30).status_code == 400
    assert borrow(client).status_code == 201
    assert borrow(client, borrower="bala").status_code == 409


def test_return(client):
    loan_id = borrow(client).get_json()["loan_id"]
    response = client.post(f"/loans/{loan_id}/return", json={"returned": "2026-12-05"})
    assert response.status_code == 200
    assert response.get_json()["returned"] == "2026-12-05"
    again = {"returned": "2026-12-06"}
    assert client.post(f"/loans/{loan_id}/return", json=again).status_code == 400
    assert client.post("/loans/L-1/return", json=again).status_code == 404
    assert client.post(f"/loans/{loan_id}/return", data="x").status_code == 400
