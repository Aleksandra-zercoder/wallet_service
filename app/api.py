from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.crud import apply_operation, ensure_wallet_exists
from app.schemas import OperationIn, OperationOut, WalletOut

router = APIRouter(prefix="/api/v1")


@router.get("/wallets/{wallet_id}", response_model=WalletOut, status_code=status.HTTP_200_OK)
async def get_wallet(wallet_id: UUID, session: AsyncSession = Depends(get_session)):
    wallet = await ensure_wallet_exists(session, wallet_id)
    await session.commit()
    return WalletOut(wallet_id=wallet.id, balance=wallet.balance)


@router.post(
    "/wallets/{wallet_id}/operation",
    response_model=OperationOut,
    status_code=status.HTTP_201_CREATED,  # важно: 201 и при повторе
)
async def post_operation(
    wallet_id: UUID,
    payload: OperationIn,
    session: AsyncSession = Depends(get_session),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    wallet, op, created = await apply_operation(
        session=session,
        wallet_id=wallet_id,
        operation_type=payload.operation_type,
        amount=payload.amount,
        idempotency_key=idempotency_key,
    )
    # всегда 201, как требуют тесты
    await session.commit()
    return OperationOut(wallet_id=wallet.id, balance=wallet.balance, operation_id=op.id)


# На всякий случай оставим синоним, если где-то использовался множественный путь
@router.post(
    "/wallets/{wallet_id}/operations",
    response_model=OperationOut,
    status_code=status.HTTP_201_CREATED,
)
async def post_operations_alias(
    wallet_id: UUID,
    payload: OperationIn,
    session: AsyncSession = Depends(get_session),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    return await post_operation(wallet_id, payload, session, idempotency_key)
