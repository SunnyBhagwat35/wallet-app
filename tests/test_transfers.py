from fastapi.testclient import TestClient

from app import app


def create_account(client):
    response = client.post("/accounts")
    assert response.status_code == 201
    return response.json()["id"]


def balance(client, account_id):
    response = client.get(f"/accounts/{account_id}")
    assert response.status_code == 200
    return response.json()["balance"]


def test_transfer_succeeds_and_updates_both_balances(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLET_DB", str(tmp_path / "wallet.db"))

    with TestClient(app) as client:
        source = create_account(client)
        destination = create_account(client)
        assert client.post(f"/accounts/{source}/deposits", json={"amount": 500}).status_code == 200

        response = client.post(
            "/transfers",
            json={
                "source_account_id": source,
                "destination_account_id": destination,
                "amount": 175,
            },
        )

        assert response.status_code == 200
        assert response.json()["transaction_id"] > 0
        assert balance(client, source) == 325
        assert balance(client, destination) == 175


def test_transfer_with_insufficient_funds_changes_neither_balance(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLET_DB", str(tmp_path / "wallet.db"))

    with TestClient(app) as client:
        source = create_account(client)
        destination = create_account(client)
        assert client.post(f"/accounts/{source}/deposits", json={"amount": 100}).status_code == 200

        response = client.post(
            "/transfers",
            json={
                "source_account_id": source,
                "destination_account_id": destination,
                "amount": 101,
            },
        )

        assert response.status_code == 409
        assert response.json() == {
            "error": {"code": "insufficient_funds", "message": "Insufficient funds"}
        }
        assert balance(client, source) == 100
        assert balance(client, destination) == 0


def test_missing_destination_is_reported_before_insufficient_funds(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLET_DB", str(tmp_path / "wallet.db"))

    with TestClient(app) as client:
        source = create_account(client)
        response = client.post(
            "/transfers",
            json={
                "source_account_id": source,
                "destination_account_id": source + 100,
                "amount": 1,
            },
        )

        assert response.status_code == 404
        assert response.json() == {
            "error": {"code": "account_not_found", "message": "Account not found"}
        }
        assert balance(client, source) == 0
