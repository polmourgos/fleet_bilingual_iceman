"""Environment-backed server settings. Never commit a populated .env file."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_issuer: str = "fleet-manager-lan"
    access_token_minutes: int = 480


def get_settings() -> Settings:
    database_url = os.getenv("FLEET_DATABASE_URL", "").strip()
    jwt_secret = os.getenv("FLEET_JWT_SECRET", "").strip()
    if not database_url:
        raise RuntimeError("FLEET_DATABASE_URL is not configured")
    if len(jwt_secret) < 32:
        raise RuntimeError("FLEET_JWT_SECRET must contain at least 32 characters")
    return Settings(
        database_url=database_url,
        jwt_secret=jwt_secret,
        access_token_minutes=int(os.getenv("FLEET_ACCESS_TOKEN_MINUTES", "480")),
    )
