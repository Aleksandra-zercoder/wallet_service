from __future__ import annotations

import uuid
import sqlalchemy as sa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Operation, Wallet


async def ensure_wallet_exists(session: AsyncSession, wallet_id) -> Wallet:
    # Блокируем кошелёк для корректной работы конкуррентных операций
    res = await session.execute(
        sa.select(Wallet).where(Wallet.id == wallet_id).with_for_update()
    )
    wallet = res.scalar_one_or_none()
    if wallet is None:
        wallet = Wallet(id=wallet_id, balance=0)
        session.add(wallet)
        await session.flush()
    return wallet


async def apply_operation(
    session: AsyncSession,
    wallet_id,
    operation_type: str,
    amount: int,
    idempotency_key: str | None,
):
    wallet = await ensure_wallet_exists(session, wallet_id)

    # идемпотентность
    if idempotency_key:
        res = await session.execute(
            sa.select(Operation)
            .where(
                Operation.wallet_id == wallet_id,
                Operation.idempotency_key == idempotency_key,
            )
            .with_for_update()
        )
        existing = res.scalar_one_or_none()
        if existing:
            # возвращаем текущее состояние, код ответа решается в API
            await session.flush()
            return wallet, existing, False

    if operation_type == "DEPOSIT":
        wallet.balance += amount
    elif operation_type == "WITHDRAW":
        if wallet.balance < amount:
            raise HTTPException(status_code=409, detail="Insufficient funds")
        wallet.balance -= amount
    else:
        raise HTTPException(status_code=400, detail="Unknown operation type")

    op = Operation(
        id=uuid.uuid4(),
        wallet_id=wallet_id,
        operation_type=operation_type,
        amount=amount,
        idempotency_key=idempotency_key,
    )
    session.add(op)
    await session.flush()

    return wallet, op, True
