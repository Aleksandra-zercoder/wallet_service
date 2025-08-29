import os

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = Field(
        default=os.getenv("DATABASE_URL", "postgresql+asyncpg://wallet:walletpass@db:5432/wallets")
    )
    app_host: str = Field(default=os.getenv("APP_HOST", "0.0.0.0"))
    app_port: int = Field(default=int(os.getenv("APP_PORT", "8000")))
    app_reload: bool = Field(default=os.getenv("APP_RELOAD", "false").lower() == "true")


settings = Settings()
