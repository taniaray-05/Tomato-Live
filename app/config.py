import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://tomato_user:change_me@localhost:5432/tomato_live")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-change-this-secret")
    eval_enabled: bool = os.getenv("EVAL_ENABLED", "true").lower() in {"1", "true", "yes"}
    webhook_secret: str = os.getenv("WEBHOOK_SECRET", "whsec_aiopen_r2_test")
    offer_timeout_seconds: int = int(os.getenv("OFFER_TIMEOUT_SECONDS", "30"))
    rider_offline_seconds: int = int(os.getenv("RIDER_OFFLINE_SECONDS", "180"))

settings = Settings()
