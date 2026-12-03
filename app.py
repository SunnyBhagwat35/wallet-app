from contextlib import asynccontextmanager, closing

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt

from db import connect, init_schema


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_schema()
    yield


app = FastAPI(lifespan=lifespan)


class WalletError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class AccountNotFoundError(WalletError):
    def __init__(self):
        super().__init__(404, "account_not_found", "Account not found")


class InsufficientFundsError(WalletError):
    def __init__(self):
        super().__init__(409, "insufficient_funds", "Insufficient funds")


class InvalidTransferError(WalletError):
    def __init__(self):
        super().__init__(422, "invalid_transfer", "Source and destination accounts must differ")


class AmountRequest(BaseModel):
    amount: StrictInt = Field(gt=0)


class TransferRequest(AmountRequest):
    source_account_id: StrictInt
    destination_account_id: StrictInt


@app.exception_handler(WalletError)
def wallet_error_handler(_: Request, error: WalletError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={"error": {"code": error.code, "message": error.message}},
    )


@app.post("/accounts", status_code=201)
def create_account() -> dict[str, int]:
    with closing(connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute("INSERT INTO accounts (balance) VALUES (0)")
        account_id = cursor.lastrowid
        connection.commit()
    return {"id": account_id, "balance": 0}


@app.get("/accounts/{account_id}")
def get_account(account_id: int) -> dict[str, int]:
    with closing(connect()) as connection:
        account = connection.execute(
            "SELECT id, balance FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
    if account is None:
        raise AccountNotFoundError()
    return {"id": account["id"], "balance": account["balance"]}


@app.post("/accounts/{account_id}/deposits")
def deposit(account_id: int, request: AmountRequest) -> dict[str, int]:
    with closing(connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (request.amount, account_id),
        )
        if cursor.rowcount == 0:
            connection.rollback()
            raise AccountNotFoundError()
        account = connection.execute(
            "SELECT id, balance FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
        transaction = connection.execute(
            "INSERT INTO transactions "
            "(type, source_account_id, destination_account_id, amount) "
            "VALUES ('deposit', NULL, ?, ?)",
            (account_id, request.amount),
        )
        transaction_id = transaction.lastrowid
        connection.commit()
    return {
        "id": account["id"],
        "balance": account["balance"],
        "transaction_id": transaction_id,
    }


@app.post("/transfers")
def transfer(request: TransferRequest) -> dict[str, int | str]:
    source_id = request.source_account_id
    destination_id = request.destination_account_id
    if source_id == destination_id:
        raise InvalidTransferError()

    with closing(connect()) as connection:
        connection.execute("BEGIN IMMEDIATE")
        destination_exists = connection.execute(
            "SELECT 1 FROM accounts WHERE id = ?", (destination_id,)
        ).fetchone()
        if destination_exists is None:
            connection.rollback()
            raise AccountNotFoundError()

        debit = connection.execute(
            "UPDATE accounts SET balance = balance - ? WHERE id = ? AND balance >= ?",
            (request.amount, source_id, request.amount),
        )
        if debit.rowcount == 0:
            source_exists = connection.execute(
                "SELECT 1 FROM accounts WHERE id = ?", (source_id,)
            ).fetchone()
            connection.rollback()
            if source_exists is None:
                raise AccountNotFoundError()
            raise InsufficientFundsError()

        destination = connection.execute(
            "UPDATE accounts SET balance = balance + ? WHERE id = ?",
            (request.amount, destination_id),
        )
        if destination.rowcount == 0:
            connection.rollback()
            raise AccountNotFoundError()

        transaction = connection.execute(
            "INSERT INTO transactions "
            "(type, source_account_id, destination_account_id, amount) "
            "VALUES ('transfer', ?, ?, ?)",
            (source_id, destination_id, request.amount),
        )
        transaction_id = transaction.lastrowid
        connection.commit()
    return {
        "status": "completed",
        "amount": request.amount,
        "transaction_id": transaction_id,
    }
