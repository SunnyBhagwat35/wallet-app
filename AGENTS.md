# Rules for this repo

## Stack
- Python 3.11+, FastAPI, stdlib sqlite3 (no ORM), pytest, httpx for TestClient.
- Route handlers are plain `def`, not `async def` (sqlite3 is blocking).

## Money
- Amounts are integers in paise. Never use float or Decimal.
- Amounts must be strict ints > 0 (pydantic StrictInt, Field(gt=0)).

## Database
- One connection per request/thread. Never share a connection across threads.
- Open connections with isolation_level=None; use BEGIN IMMEDIATE for writes.
- All SQL is parameterized. No f-strings or string concatenation in SQL.
- accounts.balance has CHECK (balance >= 0).

## Transfers
- Debit with a single conditional UPDATE (... WHERE id = ? AND balance >= ?).
  Never SELECT the balance and then UPDATE separately.
- Debit, credit and ledger insert happen in one transaction.

## Errors
- One shape everywhere: {"error": {"code": "...", "message": "..."}}.
- 404 unknown account, 409 insufficient funds, 422 invalid input.

## Workflow
- Small changes. Run `pytest -q` after every change and show the result.
- Do not add features I didn't ask for.
- No secrets, .env files or .db files in the repo.