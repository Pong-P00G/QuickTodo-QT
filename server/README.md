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

## Reminder push

With Firebase credentials configured, a background loop pushes due reminders to
registered device tokens every `REMINDER_DISPATCH_SECONDS` (default 60; set to 0
to disable). Delivered reminders are stamped `sent_at` in the same way the
client poll does, so each one fires once. Invalid FCM tokens are cleared from
`devices` automatically.

## Production

- Schema changes come only from migrations: run `uv run --frozen --no-dev
  alembic upgrade head` before the API starts (e.g. a Railway pre-deploy
  command). `AUTO_CREATE_SCHEMA` stays `false` — startup never silently
  creates an unversioned schema.
- Credentials come from the environment: set `FIREBASE_CREDENTIALS_JSON` (the
  whole service-account JSON on one line) or `FIREBASE_CREDENTIALS` (a file
  path, when a mount is available).
- `CORS_ORIGINS` must list the deployed SPA origin (e.g. the Vercel domain),
  comma-separated.

