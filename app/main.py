from __future__ import annotations

from fastapi import FastAPI

from app.api import router
from app.db import engine

app = FastAPI(title="Wallet Service")
app.include_router(router)


@app.on_event("shutdown")
async def _shutdown() -> None:
    # аккуратно закрываем соединения с БД
    await engine.dispose()
