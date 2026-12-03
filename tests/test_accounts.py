import sqlite3

from fastapi.testclient import TestClient

from app import app


def test_create_and_read_account(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLET_DB", str(tmp_path / "wallet.db"))

    with TestClient(app) as client:
        created = client.post("/accounts")
        assert created.status_code == 201
        account = created.json()
        assert account["balance"] == 0

        deposited = client.post(
            f"/accounts/{account['id']}/deposits", json={"amount": 500}
        )
        assert deposited.status_code == 200
        assert deposited.json()["transaction_id"] > 0

        read = client.get(f"/accounts/{account['id']}")
        assert read.status_code == 200
        assert read.json() == {"id": account["id"], "balance": 500}

    with sqlite3.connect(tmp_path / "wallet.db") as connection:
        transaction = connection.execute(
            "SELECT type, source_account_id, destination_account_id, amount "
            "FROM transactions WHERE id = ?",
            (deposited.json()["transaction_id"],),
        ).fetchone()
    assert transaction == ("deposit", None, account["id"], 500)
