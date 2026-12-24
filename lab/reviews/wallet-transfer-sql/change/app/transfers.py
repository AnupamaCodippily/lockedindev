from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .auth import current_user
from .db import connect

router = APIRouter()


class Transfer(BaseModel):
    from_wallet: int
    to_wallet: int
    amount: float


@router.post("/transfers")
def create_transfer(t: Transfer, user=Depends(current_user)):
    with connect() as db:
        row = db.execute("SELECT balance FROM wallets WHERE id = %s", (t.from_wallet,)).fetchone()
        if row is None:
            raise HTTPException(404, "wallet not found")
        balance = row[0]
        if balance < t.amount:
            raise HTTPException(400, "insufficient funds")

        db.execute("UPDATE wallets SET balance = %s WHERE id = %s", (balance - t.amount, t.from_wallet))
        db.commit()
        db.execute("UPDATE wallets SET balance = balance + %s WHERE id = %s", (t.amount, t.to_wallet))
        db.execute(
            "INSERT INTO transfers (from_wallet, to_wallet, amount) VALUES (%s, %s, %s)",
            (t.from_wallet, t.to_wallet, t.amount),
        )
        db.commit()
    return {"status": "ok"}
