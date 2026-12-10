"""Tests for Firebase credential resolution in ``init_firebase``."""

import json

import pytest
import firebase_admin
from firebase_admin import credentials

import src.core.firebase as firebase_module
from src.core.config import Settings


@pytest.fixture(autouse=True)
def no_firebase_app(monkeypatch):
    """Ensure no real app is initialized and clean up any that leaks."""
    monkeypatch.setattr(firebase_admin, "_apps", {}, raising=False)
    yield
    firebase_admin._apps = {}


def _settings(**overrides) -> Settings:
    values = {"firebase_credentials": None, "firebase_credentials_json": None}
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_missing_credentials_names_both_variables(monkeypatch):
    monkeypatch.setattr(firebase_module.settings, "firebase_credentials", None)
    monkeypatch.setattr(firebase_module.settings, "firebase_credentials_json", None)

    with pytest.raises(RuntimeError, match="FIREBASE_CREDENTIALS_JSON"):
        firebase_module.init_firebase()


def test_inline_json_initializes_certificate(monkeypatch):
    service_account = {
        "type": "service_account",
        "project_id": "quicktodo",
        "private_key": "-----BEGIN PRIVATE KEY-----\nkey\n-----END PRIVATE KEY-----\n",
        "client_email": "api@quicktodo.iam.gserviceaccount.com",
    }
    captured = {}

    def fake_certificate(info):
        credential = object()
        captured["info"] = info
        captured["credential"] = credential
        return credential

    def fake_initialize_app(credential, *_args, **_kwargs):
        captured["initialized"] = credential is captured["credential"]

    monkeypatch.setattr(firebase_module.settings, "firebase_credentials", None)
    monkeypatch.setattr(firebase_module.settings, "firebase_credentials_json", json.dumps(service_account))
    monkeypatch.setattr(credentials, "Certificate", fake_certificate)
    monkeypatch.setattr(firebase_admin, "initialize_app", fake_initialize_app)

    firebase_module.init_firebase()

    assert captured["initialized"] is True


def test_invalid_inline_json_fails_readable(monkeypatch):
    monkeypatch.setattr(firebase_module.settings, "firebase_credentials", None)
    monkeypatch.setattr(firebase_module.settings, "firebase_credentials_json", "{not json")

    with pytest.raises(RuntimeError, match="not valid JSON"):
        firebase_module.init_firebase()
