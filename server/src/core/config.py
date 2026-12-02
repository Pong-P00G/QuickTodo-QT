import json
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from functools import lru_cache

class Settings(BaseSettings):

    database_url: str = "postgresql+asyncpg://localhost:5432/todo_db"
    # Optional: only needed when the Firebase-backed API actually starts.
    firebase_credentials: str | None = None
    # NoDecode: keep the env value as a raw string so split_origins can parse
    # "a,b" as well as a JSON list (pydantic-settings would otherwise require JSON).
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    cookie_secure: bool = False
    debug: bool = False
    # Signs the API's own access tokens. Override in every real deployment.
    secret_key: str = "dev-only-insecure-secret-change-me"
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    # Firebase compares token issue times against the local clock with no leeway,
    # so a host clock a few seconds fast rejects every freshly issued token with
    # "Token used too early". Allow a small skew instead of failing sign-in.
    token_clock_skew_seconds: int = 15
    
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
