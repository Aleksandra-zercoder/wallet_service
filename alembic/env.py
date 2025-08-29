from __future__ import annotations

import asyncio
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

# Этот файл читается Alembic'ом.
config = context.config

# Логирование Alembic
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Мы не используем autogenerate по metadata; пишем миграции руками.
target_metadata = None

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL env var is not set")


def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    try:
        async with engine.connect() as conn:
            await conn.run_sync(do_run_migrations)
    finally:
        await engine.dispose()


# Мы явно не поддерживаем оффлайн-режим
if context.is_offline_mode():
    raise SystemExit("Offline migrations are not supported")

# Гвард от случайного повторного запуска в одном процессе
if not globals().get("_ALEMBIC_ALREADY_RAN"):
    globals()["_ALEMBIC_ALREADY_RAN"] = True
    asyncio.run(run_migrations_online())
