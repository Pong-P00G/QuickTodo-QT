import json
from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):

    database_url: str = "postgresql+asyncpg://localhost:5432/todo_db"
    # Optional: only needed when the Firebase-backed API actually starts.
    neon_database_url: str = "NEON_DATABASE"
    # neon database
    firebase_credentials: str | None = None
    # Alternative to a file path: the full service-account JSON as one env var
    # (Railway/Neon style deployments have no repo file to point at).
    firebase_credentials_json: str | None = None
    # NoDecode: keep the env value as a raw string so split_origins can parse
    # "a,b" as well as a JSON list (pydantic-settings would otherwise require JSON).
    # CI runs against 127.0.0.1:3000; include both localhost and 127.0.0.1.
    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    cookie_secure: bool = False
    debug: bool = False
    # Signs the API's own access tokens. Override in every real deployment.
    secret_key: str = "dev-only-insecure-secret-change-me"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    # Production schema comes from `alembic upgrade head`; create_all is a
    # local-dev convenience and must stay off in deployments.
    auto_create_schema: bool = False
    # Firebase compares token issue times against the local clock with no leeway,
    # so a host clock a few seconds fast rejects every freshly issued token with
    # "Token used too early". Allow a small skew instead of failing sign-in.
    token_clock_skew_seconds: int = 15
    # Admin-uploaded garden models live outside the repo build and are served
    # read-only from /garden-assets.
    garden_assets_dir: str = str(Path(__file__).resolve().parents[2] / "garden_assets")
    garden_upload_max_mb: int = 50
    # How often the server pushes due reminders through FCM. 0 disables the
    # loop; clients still poll /reminders/due while the app is open.
    reminder_dispatch_seconds: int = 60
    
    model_config = SettingsConfigDict (
        env_file=".env",
        env_file_encoding= "utf-8",
        extra= "ignore",
    )
    
    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, v):
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return []
            if v.startswith("["):
                return json.loads(v)
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
