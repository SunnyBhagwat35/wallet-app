# Wallet API

A small FastAPI wallet service. Account balances and transfer amounts are integer paise.

## Run

```bash
make run
```

The API listens at `http://127.0.0.1:8000`. Run the tests with:

```bash
make test
```

Also attached postman file attached at postman/

The database path comes from `WALLET_DB`; it defaults to `wallet.db` in the current directory. The schema is initialized when the application starts.

## Endpoints

| Method and path | Description | Example |
| --- | --- | --- |
| `POST /accounts` | Create an account with a zero balance. Returns `id` and `balance`. | `curl -i -X POST http://127.0.0.1:8000/accounts` |
| `GET /accounts/{account_id}` | Read an account's ID and balance. | `curl -i http://127.0.0.1:8000/accounts/1` |
| `POST /accounts/{account_id}/deposits` | Deposit a positive integer amount in paise. Returns the account ID, new balance, and transaction ID. | `curl -i -X POST http://127.0.0.1:8000/accounts/1/deposits -H 'Content-Type: application/json' -d '{"amount":500}'` |
| `POST /transfers` | Transfer a positive integer amount in paise between distinct accounts. Returns the transaction ID. | `curl -i -X POST http://127.0.0.1:8000/transfers -H 'Content-Type: application/json' -d '{"source_account_id":1,"destination_account_id":2,"amount":175}'` |

Create the accounts first and use the returned IDs in the other examples. Invalid amounts and same-account transfers are rejected with 422; unknown accounts return 404; insufficient funds return 409. Errors raised by the wallet use `{"error":{"code":"...","message":"..."}}`.

## Design decisions

- SQLite uses one connection per request, opened with `isolation_level=None`. Writes start with `BEGIN IMMEDIATE`.
- Transfers first check that the destination exists, so a missing destination returns 404 even when the source cannot cover the amount. They then debit with a single conditional update that checks available balance. The debit, destination credit, and transfer ledger insert are committed together; a failed step rolls the transaction back. SQLite serializes these writes, so concurrent transfers cannot spend the same funds.
- The `accounts` table enforces nonnegative balances. The append-only `transactions` table has a `type` of `deposit` or `transfer`; deposit rows have a null source account. Deposits and transfers each return the ID of their ledger row.
- Request amounts use strict positive integers; the API does not accept fractional paise.
- Schema initialization upgrades the earlier transfer-only ledger schema while retaining its existing rows.

## Verification

The tests cover account creation and readback, deposit ledger recording, successful transfer, insufficient-funds transfer, missing-destination precedence, and 200 seeded-random transfers across eight threads against a temporary file database. The concurrency test checks that the total balance is unchanged, no balance is negative, and the transfer ledger row count matches successful transfers. The last result you shared was 4 passing tests, before the latest ledger and response changes. Those latest changes still need a fresh pytest run; the shell available to Codex could not find pytest. The earlier run emitted a Starlette deprecation warning about its `httpx` TestClient integration.

The tests do not cover every validation and unknown-account case, same-account rejection, service startup through `make run`, or a process restart against the default database. No live deployment has been checked.

## What I'd change

I would add idempotency keys to transfers so a client retry after a timeout cannot apply the same transfer twice.
Also i would add a max amount cap on transfers just like banks do on different type of payments

## Working with Codex

I first asked Codex to read the brief and repository instructions and propose a core plan without writing code. I then narrowed the first implementation to the database setup and account create/read endpoints, followed by deposits and transfers, a `WalletError` hierarchy, and focused transfer tests. I specified `WALLET_DB` with a default of `wallet.db`, and requested a file-backed concurrency test with 200 random transfers across eight threads. When pytest could not import the app module, I shared the collection error and Codex added the pytest root import configuration. I also explained that I run the project in WSL and supplied the passing test output from that environment. Most recently, I asked for typed ledger rows for deposits and transfers, nullable deposit sources, destination-not-found precedence over insufficient funds, and transaction IDs in both responses. I asked Codex to keep changes limited to those items.
