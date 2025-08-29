from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WalletOut(BaseModel):
    wallet_id: UUID
    balance: int

    model_config = ConfigDict(from_attributes=True)


class OperationIn(BaseModel):
    operation_type: Literal["DEPOSIT", "WITHDRAW"]
    amount: int = Field(..., gt=0)


class OperationOut(BaseModel):
    wallet_id: UUID
    balance: int
    operation_id: UUID | None = None

    model_config = ConfigDict(from_attributes=True)
