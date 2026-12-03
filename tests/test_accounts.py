from fastapi.testclient import TestClient

from app import app


def test_create_and_read_account(tmp_path, monkeypatch):
    monkeypatch.setenv("WALLET_DB_PATH", str(tmp_path / "wallet.sqlite3"))

    with TestClient(app) as client:
        created = client.post("/accounts")
        assert created.status_code == 201
        account = created.json()
        assert account["balance"] == 0

        read = client.get(f"/accounts/{account['id']}")
        assert read.status_code == 200
        assert read.json() == account
