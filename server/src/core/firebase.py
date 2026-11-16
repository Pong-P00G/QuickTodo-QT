from pathlib import Path

import firebase_admin
from firebase_admin import credentials
from pydantic_settings import SettingsConfigDict

from .config import settings

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")


def init_firebase() -> None:
    if firebase_admin._apps:
        return

    if not settings.firebase_credentials:
        raise RuntimeError(
            "FIREBASE_CREDENTIALS is not set: add the path to your Firebase "
            "service-account JSON to server/.env"
        )

    key_path = Path(settings.firebase_credentials)
    if not key_path.is_absolute():
        key_path = ENV_FILE.parent / key_path

    if not key_path.is_file():
        raise RuntimeError(
            f"FIREBASE_CREDENTIALS does not point to a file: {str(key_path)!r}. "
            "It must be the path to the downloaded service-account JSON key, "
            "not the service-account email."
        )

    firebase_admin.initialize_app(credentials.Certificate(str(key_path)))