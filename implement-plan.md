# Implementation plan — executing `plan.md`

`plan.md` covers the architecture and decisions; this file is the work order:
which files change, in what order, and how each task is verified. Every task is
independently committable and leaves the repo green.

Status legend: `[x]` done, `[ ]` to do.

| # | Task | Depends on |
| --- | --- | --- |
| 0 | Railway Dockerfile + Vercel config | — |
| 1 | `reminders` baseline migration | — |
| 2 | Gate `create_all` behind a setting | 1 |
| 3 | Firebase credentials from inline JSON | — |
| 4 | `.env.example` / README updates | 2, 3 |
| 5 | Migration verification on an empty DB | 1–4 |
| 6 | Neon project + engine tuning | 5 |
| 7 | Railway service | 0, 3, 5, 6 |
| 8 | Vercel project | 0, 7 |
| 9 | R2 upload + model cleanup | 8 |

---

## Task 0 — Railway Dockerfile + Vercel config

- [x] `server/Dockerfile` — `python:3.15-slim`, uv from the official image,
  runtime deps only (`uv sync --frozen --no-dev --no-install-project`), start
  with `uv run --frozen --no-dev --no-sync uvicorn src.main:app --port ${PORT:-8000}`.
- [x] `server/.dockerignore` — keeps `.env`, `secrets/`, `.venv/`, `tests/`,
  caches and coverage out of the build context.
- [x] `vue-project/vercel.json` — SPA rewrite to `/index.html` plus
  `Cross-Origin-Opener-Policy: same-origin-allow-popups` on every route.

Verification done (Docker daemon is not running on this machine, so no image
build): `vercel.json` parses; `uv lock --check` passes; a clean environment built
with `uv sync --frozen --no-dev --no-install-project` imports `src.main`
(21 routes), starts `uvicorn --lifespan off`, and answers `/health` with
`{"status":"ok"}`; `boto3` is absent from that environment, confirming dev-only
dependencies are not needed at runtime.

Acceptance: `docker build -t quicktodo-api server` succeeds on a machine with a
running daemon, and Railway builds from this Dockerfile instead of Railpack.

## Task 1 — `reminders` baseline migration

Files:

- `server/migrations/versions/<rev>_create_reminders_table.py` (new)
- `server/migrations/versions/e3a1c7d9f4b2_reminder_project_targets.py`
  (`down_revision` → the new revision, docstring `Revises:` line too)

Steps:

1. `down_revision = 'b2f5d8c1a9e4'` — the revision `e3a1c7d9f4b2` currently
   follows, so the chain stays linear: `b2f5d8c1a9e4 → <rev> → e3a1c7d9f4b2 →
   f4b8d2c6a1e9`.
2. Guard the whole `upgrade()` on
   `sa.inspect(op.get_bind()).has_table('reminders')`: local databases already
   have the table from `create_all`, and must not fail on upgrade.
3. Create only the **pre-`e3a1c7d9f4b2` shape**; the two following migrations add
   `project_id` and `is_daily` (creating the current model shape would make
   those `ALTER`s fail with duplicate columns).

```python
"""reminders table

Alembic had no baseline for ``reminders``: the table only ever existed through
``Base.metadata.create_all`` at startup, which made ``upgrade head`` fail on an
empty database.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "<rev>"
down_revision: Union[str, Sequence[str], None] = "b2f5d8c1a9e4"


def upgrade() -> None:
    if sa.inspect(op.get_bind()).has_table("reminders"):
        return  # filled in by create_all before Alembic ran

    op.create_table(
        "reminders",
        sa.Column("reminder_id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("todo_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["todo_id"], ["todos.todo_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("reminder_id"),
    )


def downgrade() -> None:
    op.drop_table("reminders")
```

Acceptance: on an empty database `upgrade head` creates `reminders` and applies
both follow-up `ALTER`s; on a `create_all`-built database the new revision is a
no-op and the rest still applies.

## Task 2 — Gate `create_all` behind a setting

Files: `server/src/core/config.py`, `server/src/main.py`.

1. Add `auto_create_schema: bool = False` to `Settings`.
2. In `lifespan`, wrap only the `Base.metadata.create_all` block:

```python
if settings.auto_create_schema:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

3. Keep `seed_catalog()` unconditional; in production it runs after
   `alembic upgrade head` in the pre-deploy step.

Acceptance: app boots against a migrated database with the flag unset; setting
`AUTO_CREATE_SCHEMA=true` still creates missing tables locally; with the flag
unset and no migrations applied, startup fails loudly at `seed_catalog`
(desired: never silently create an unversioned schema in production).

## Task 3 — Firebase credentials from inline JSON

Files: `server/src/core/config.py`, `server/src/core/firebase.py`.

1. Add `firebase_credentials_json: str | None = None`.
2. In `init_firebase()`, resolve in this order:

```python
if settings.firebase_credentials_json:
    info = json.loads(settings.firebase_credentials_json)  # raises on bad JSON
    firebase_admin.initialize_app(credentials.Certificate(info))
    return
# existing file-path branch stays as the fallback
```

3. Keep the current error when neither is set, but mention both variables.

Acceptance: with only `FIREBASE_CREDENTIALS_JSON` set (no file on disk) the API
starts and `POST /auth/firebase` works; invalid JSON fails at boot with a
readable message; the file-path flow still works unchanged.

## Task 4 — Documentation and env templates

- `server/.env.example`: add `AUTO_CREATE_SCHEMA=false` and
  `FIREBASE_CREDENTIALS_JSON=` (documented as the alternative to the path, with
  a note that it is one line of JSON).
- `server/README.md`: short "Production" subsection — migrations are the only
  schema source there, credentials come from env, `CORS_ORIGINS` must list the
  SPA origin.
- `plan.md` checkboxes updated as tasks land.

## Task 5 — Verify migrations on an empty database

Throwaway Postgres, never production:

```sh
docker run --rm -d --name qt-migrate -e POSTGRES_PASSWORD=pass -p 55432:5432 postgres:18
cd server
export DATABASE_URL='postgresql+asyncpg://postgres:pass@localhost:55432/postgres'
uv run alembic upgrade head
uv run alembic heads        # exactly one
uv run alembic check        # no pending autogenerate diff
uv run alembic downgrade base && uv run alembic upgrade head
psql "$DATABASE_URL" -c '\d reminders'   # project_id + is_daily present
docker rm -f qt-migrate
```

If the Docker daemon is unavailable, use a disposable Neon branch instead and
delete it afterwards.

Acceptance: all commands succeed, `\d reminders` matches the `Reminder` model,
and `uv run pytest` still passes.

## Task 6 — Neon project and engine tuning

1. Create the Neon project: Postgres 18, region closest to Railway.
2. Rewrite the direct connection string for asyncpg:
   `postgresql+asyncpg://…/neondb?ssl=require` (drop `sslmode` and
   `channel_binding`, which `asyncpg.connect` rejects; URL-encode the password).
3. `server/src/core/database.py`: `pool_size=5`, `max_overflow=5` (one Railway
   instance; keep `pool_pre_ping`/`pool_recycle`).
4. Save the URL as `DATABASE_URL` in Railway; keep the direct host for Alembic.
   If the pooled `-pooler` host is used later, append
   `&prepared_statement_cache_size=0`.

Acceptance: a local `uv run alembic upgrade head` against Neon works, and
`uv run alembic check` reports no diff.

## Task 7 — Railway service

1. New project from the GitHub repo, root directory `server/`, builder
   Dockerfile (never Railpack: it defaults to Python 3.13).
2. Pre-deploy: `uv run --frozen --no-dev alembic upgrade head`.
3. Healthcheck path `/health`; enable public networking and note the origin.
4. Environment variables: `DATABASE_URL`, `FIREBASE_CREDENTIALS_JSON`,
   `CORS_ORIGINS` (Vercel origin), `COOKIE_SECURE=true`, `SECRET_KEY`,
   `DEBUG=false`, `AUTO_CREATE_SCHEMA=false`.
5. Deploy and read the migration output in the deploy log.

Acceptance: `curl https://<service>.up.railway.app/health` → `{"status":"ok"}`;
`GET /garden/species` returns seeded rows; `GET /reminders` with a Bearer token
works; logs show no missing-table errors.

## Task 8 — Vercel project

1. Import the repo, root directory `vue-project`, framework Vite, build
   `npm run build`, output `dist`, Node 22.
2. `vue-project/vercel.json` is already in place (rewrite + COOP header).
3. Environment variables: `VITE_API_BASE_URL` (Railway origin),
   `VITE_ASSET_BASE_URL` (empty until Task 9), and all `VITE_FIREBASE_*`.
4. Add the production domain (and preview domain, if sign-in is tested there) to
   Firebase → Authentication → Settings → **Authorized domains**.
5. Redeploy after every `VITE_*` change — Vite bakes values at build time.

Acceptance: deep links (e.g. `/garden`) load without a 404; `curl -I` shows
`cross-origin-opener-policy: same-origin-allow-popups`; Google and email sign-in
succeed; API calls go to the Railway origin, not localhost.

## Task 9 — R2 upload and model cleanup

Already in code: `src/lib/assets.ts`, the three loaders, the sync script, tests.

1. Create the bucket, attach a public custom domain, and allow `GET`/`HEAD` from
   the app origin in the bucket CORS policy.
2. Fill `R2_*` in `server/.env`; dry-run, then upload:

   ```sh
   cd server
   uv run python scripts/sync_r2_assets.py --dry-run   # ~397 files / 49 MiB
   uv run python scripts/sync_r2_assets.py
   ```

3. `curl -I https://<asset-host>/garden/models/<file>.glb` → `200`,
   `content-type: model/gltf-binary`.
4. Set `VITE_ASSET_BASE_URL` in Vercel, redeploy, confirm garden/shop/home render.
5. Only then: `git rm -r vue-project/public/garden/models` (keep
   `public/garden/data`).

Acceptance: no 404s for GLBs in the production network tab, and the repo no
longer carries the 49 MB.

## Definition of done

- [ ] `alembic upgrade head` works on an empty database; one head; `alembic check` clean.
- [ ] Railway deploy is green, `/health` OK, pre-deploy migrations logged.
- [ ] Vercel deploy is green, sign-in works, COOP header present, SPA routes resolve.
- [ ] Models load from R2; local GLBs removed; `VITE_ASSET_BASE_URL` set in Vercel.
- [ ] CI on `master` stays green; no secret committed anywhere.
