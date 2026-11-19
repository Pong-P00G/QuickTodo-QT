# server

FastAPI backend for QuickTodo.

## Setup

```sh
uv sync
```

Configure `server/.env` (`DATABASE_URL`, `FIREBASE_CREDENTIALS`, `CORS_ORIGINS`)
before starting the API.

## Run

```sh
uv run uvicorn src.main:app --reload --port 8000
```

## Tests

```sh
uv run pytest
```

The auth tests fake Firebase and the database, so they need no Postgres instance
or Firebase credentials.
