import asyncio
import uuid

import pytest
from fastapi.routing import APIRoute

from app.main import app

BASE = "/api/v1/wallets"
OP = "operation"


# Определяем, какой именно эндпоинт есть в приложении: /operation или /operations
def _detect_op_suffix() -> str:
    candidates = set()
    for r in app.router.routes:
        if isinstance(r, APIRoute) and r.path.startswith(f"{BASE}/{{wallet_id}}/"):
            suffix = r.path.split("}/", 1)[-1].strip("/")
            candidates.add(suffix)
    # приоритет — 'operation', иначе берём любое найденное
    if "operation" in candidates:
        return "operation"
    if "operations" in candidates:
        return "operations"
    # если что-то экзотическое — просто вернём то, что есть (или упадём позже понятной ошибкой)
    return next(iter(candidates)) if candidates else "operation"


OP = _detect_op_suffix()


@pytest.mark.asyncio
async def test_get_creates_wallet_and_returns_zero_balance(client):
    wallet_id = uuid.uuid4()
    r = await client.get(f"{BASE}/{wallet_id}")
    assert r.status_code == 200
    data = r.json()
    assert data["wallet_id"] == str(wallet_id)
    assert data["balance"] == 0


@pytest.mark.asyncio
async def test_deposit_and_balance(client):
    wallet_id = uuid.uuid4()
    r = await client.post(
        f"{BASE}/{wallet_id}/{OP}",
        json={"operation_type": "DEPOSIT", "amount": 1000},
    )
    assert r.status_code == 201
    assert r.json()["balance"] == 1000

    r = await client.get(f"{BASE}/{wallet_id}")
    assert r.status_code == 200
    assert r.json()["balance"] == 1000


@pytest.mark.asyncio
async def test_idempotency_key(client):
    wallet_id = uuid.uuid4()
    headers = {"Idempotency-Key": "k-dep-1"}

    r1 = await client.post(
        f"{BASE}/{wallet_id}/{OP}",
        json={"operation_type": "DEPOSIT", "amount": 500},
        headers=headers,
    )
    r2 = await client.post(
        f"{BASE}/{wallet_id}/{OP}",
        json={"operation_type": "DEPOSIT", "amount": 500},
        headers=headers,
    )

    assert r1.status_code == 201
    assert r2.status_code == 201

    r = await client.get(f"{BASE}/{wallet_id}")
    assert r.json()["balance"] == 500


@pytest.mark.asyncio
async def test_concurrent_withdraw(client):
    wallet_id = uuid.uuid4()
    # депозит 500
    r = await client.post(
        f"{BASE}/{wallet_id}/{OP}",
        json={"operation_type": "DEPOSIT", "amount": 500},
    )
    assert r.status_code == 201

    # 10 параллельных списаний по 100
    tasks = [
        client.post(
            f"{BASE}/{wallet_id}/{OP}",
            json={"operation_type": "WITHDRAW", "amount": 100},
        )
        for _ in range(10)
    ]
    results = await asyncio.gather(*tasks)
    codes = [res.status_code for res in results]
    assert sum(c == 201 for c in codes) == 5
    assert sum(c == 409 for c in codes) == 5

    r = await client.get(f"{BASE}/{wallet_id}")
    assert r.json()["balance"] == 0
