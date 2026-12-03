import random
import sqlite3
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app import app


def test_concurrent_transfers_preserve_total_and_match_ledger(tmp_path, monkeypatch):
    database_path = tmp_path / "wallet.db"
    monkeypatch.setenv("WALLET_DB", str(database_path))
    initial_deposits = [10_000, 8_000, 6_000, 4_000, 2_000]
    initial_total = sum(initial_deposits)

    with TestClient(app) as client:
        account_ids = [client.post("/accounts").json()["id"] for _ in initial_deposits]
        for account_id, amount in zip(account_ids, initial_deposits):
            response = client.post(
                f"/accounts/{account_id}/deposits", json={"amount": amount}
            )
            assert response.status_code == 200

        rng = random.Random(42)
        transfers = []
        for _ in range(200):
            source, destination = rng.sample(account_ids, 2)
            transfers.append(
                {
                    "source_account_id": source,
                    "destination_account_id": destination,
                    "amount": rng.randint(1, initial_total),
                }
            )

        def send_transfer(transfer):
            return client.post("/transfers", json=transfer)

        with ThreadPoolExecutor(max_workers=8) as executor:
            responses = list(executor.map(send_transfer, transfers))

        assert all(response.status_code in (200, 409) for response in responses)
        successful_transfers = sum(response.status_code == 200 for response in responses)

        balances = [
            client.get(f"/accounts/{account_id}").json()["balance"]
            for account_id in account_ids
        ]
        assert all(balance >= 0 for balance in balances)
        assert sum(balances) == initial_total

    with sqlite3.connect(database_path) as connection:
        transfer_count = connection.execute(
            "SELECT COUNT(*) FROM transactions WHERE type = 'transfer'"
        ).fetchone()[0]
    assert transfer_count == successful_transfers
