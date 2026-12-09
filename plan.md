# Deployment plan — QuickTodo

Move the app from local development to a production deployment:

| Piece | Provider | Notes |
| --- | --- | --- |
| Database | **Neon Postgres 18** | Replaces the local `postgresql` container |
| API | **Railway** | FastAPI + `uvicorn`, migrations run pre-deploy |
| Web | **Vercel** | Vue 3 + Vite SPA (`vue-project`) |
| Model storage | **Cloudflare R2** | Garden GLB models, 397 files / 49 MiB |

The order below matters: database first (so the API has somewhere to connect),
then the API, then the SPA pointed at the API, then the assets.

Status legend: `[x]` done, `[ ]` to do.

---

## Current state

What works today:

- `server/` — FastAPI app (`src.main:app`), async SQLAlchemy over `asyncpg`,
  Firebase auth, Alembic migrations in `server/migrations/versions`.
- `vue-project/` — Vue 3 + Vite SPA, Firebase web auth, Three.js garden models
  served from `vue-project/public/garden/models` (49 MB).
- CI (`.github/workflows/ci.yml`): server pytest, web type-check + vitest, and a
  runtime smoke test for the COOP/CORS headers.

What is missing for production:

1. `alembic upgrade head` **fails on an empty database**: no migration creates
   the `reminders` table. `e3a1c7d9f4b2` and `f4b8d2c6a1e9` only `ALTER` it.
   It works locally only because `Base.metadata.create_all` runs in
   `src/main.py` at startup.
2. `FIREBASE_CREDENTIALS` only accepts a **file path**, which is awkward on
   Railway (no repo file, secrets are env vars).
3. Engine is tuned for a local Postgres (`pool_size=20`, `max_overflow=0`), and
   Neon's copied connection string is not directly usable by `asyncpg`.
4. No `Dockerfile` for the API and no `vercel.json` for the SPA; `requires-python
   = ">=3.15"` rules out Railway's Railpack default (3.13).

---

## Phase 0 — Repo prep (no provider accounts needed)

- [ ] **Baseline migration for `reminders`**

  Add `server/migrations/versions/<rev>_create_reminders_table.py`:

  - `down_revision = 'b2f5d8c1a9e4'` (the revision `e3a1c7d9f4b2` currently
    revises), and update `e3a1c7d9f4b2`'s `down_revision` to the new revision so
    the chain stays linear.
  - Guard with `sa.inspect(op.get_bind()).has_table('reminders')` and return
    early when it exists — existing dev databases were filled in by
    `create_all`, so the migration must be a no-op there.
  - Create the **pre-`e3a1c7d9f4b2` shape** only (the later migrations add
    `project_id` and `is_daily`; creating the current model shape would make
    those `ALTER`s fail):

    | Column | Type |
    | --- | --- |
    | `reminder_id` | Integer PK, autoincrement |
    | `todo_id` | Integer, FK `todos.todo_id` ON DELETE CASCADE, NOT NULL |
    | `user_id` | Integer, FK `users.user_id` ON DELETE CASCADE, NOT NULL |
    | `title` | String(200), NOT NULL |
    | `message` | Text, nullable |
    | `remind_at` | DateTime(timezone=True), NOT NULL |
    | `is_active` | Boolean, NOT NULL, server default TRUE |
    | `sent_at` | DateTime(timezone=True), nullable |
    | `created_at` | DateTime(timezone=True), NOT NULL |
    | `updated_at` | DateTime(timezone=True), NOT NULL |

- [ ] **Gate `create_all`** — in `server/src/main.py`, replace the unconditional
  `Base.metadata.create_all` with `settings.auto_create_schema` (new setting,
  default `False`; set `AUTO_CREATE_SCHEMA=true` in local `.env` if you rely on
  it). Keep `seed_catalog()`; it assumes tables already exist and runs after
  `alembic upgrade head` in every environment.

- [ ] **Accept Firebase credentials as JSON** — in `server/src/core/firebase.py`,
  accept either a path or an inline JSON object: if the value starts with `{`,
  parse it and call `credentials.Certificate(dict)`, otherwise keep the current
  file lookup. Add `FIREBASE_CREDENTIALS_JSON` as a documented alternative in
  `server/.env.example`.

- [ ] **Verify on a throwaway database** (any empty Postgres, see Phase 1 for the
  URL format):

  ```sh
  cd server
  uv run alembic upgrade head
  uv run alembic heads          # exactly one head
  uv run alembic check          # no pending autogenerate diff
  uv run alembic downgrade base && uv run alembic upgrade head
  ```

- [ ] Run the existing checks (`uv run pytest`, `npm run type-check`,
  `npm run test:unit`) so the prep lands green.

---

## Phase 1 — Neon Postgres 18

- [ ] Create the Neon project: **Postgres 18**, region closest to the Railway
  service (same cloud region keeps latency down).
- [ ] Copy the **direct** (unpooled) connection string, not the `-pooler` one.
- [ ] Rewrite it for SQLAlchemy + asyncpg. Neon hands out:

  ```
  postgresql://user:pass@ep-xxx.region.aws.neon.tech/neondb?sslmode=require&channel_binding=require
  ```

  The app needs:

  ```
  postgresql+asyncpg://user:pass@ep-xxx.region.aws.neon.tech/neondb?ssl=require
  ```

  Reasons (verified against the installed driver): SQLAlchemy forwards the URL
  query straight to `asyncpg.connect`, which rejects `sslmode` and
  `channel_binding` with `TypeError`; `ssl=require` is the supported spelling.
  URL-encode reserved characters in the password (`@` → `%40`, `#` → `%23`,
  `/` → `%2F`).

- [ ] **Pool sizing** — in `server/src/core/database.py`, set `pool_size=5`,
  `max_overflow=5` (one Railway instance; Neon counts connections per project).
  Keep `pool_pre_ping`/`pool_recycle`.
- [ ] If you prefer the pooled `-pooler` host later, add
  `&prepared_statement_cache_size=0` to the URL; PgBouncer's transaction mode
  breaks asyncpg's prepared statements. **Alembic must always use the direct
  URL**, so keep both strings available and pick per command.
- [ ] Store the final URL as `DATABASE_URL` for both Railway and migrations.

---

## Phase 2 — Railway (FastAPI)

- [x] **Dockerfile** in `server/` (Railpack's default Python is 3.13 and will
  fail on `requires-python = ">=3.15"`):

  `server/Dockerfile` builds the image on `python:3.15-slim`, installs runtime
  dependencies with `uv sync --frozen --no-dev --no-install-project`, and starts
  with `uv run --frozen --no-dev --no-sync uvicorn src.main:app --port
  ${PORT:-8000}`. `--no-sync` stops uv from re-resolving dependencies on every
  container start. `server/.dockerignore` keeps `.env`, `secrets/`, `.venv/`,
  `tests/` and coverage output out of the image. No `--reload`, no dev group.

- [ ] **Railway service settings**
  - Root directory `server/`, builder Dockerfile.
  - Pre-deploy command: `uv run --frozen --no-dev alembic upgrade head` (direct
    Neon URL).
  - Healthcheck path `/health`.
  - Public networking enabled; note the `https://<service>.up.railway.app`
    origin for CORS and `VITE_API_BASE_URL`.

- [ ] **Environment variables**

  | Variable | Value |
  | --- | --- |
  | `DATABASE_URL` | `postgresql+asyncpg://...?ssl=require` (direct host) |
  | `FIREBASE_CREDENTIALS_JSON` | full service-account JSON (or a mounted file + `FIREBASE_CREDENTIALS`) |
  | `CORS_ORIGINS` | `https://<app>.vercel.app` (+ custom domain, comma-separated) |
  | `COOKIE_SECURE` | `true` |
  | `SECRET_KEY` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
  | `DEBUG` | `false` |
  | `AUTO_CREATE_SCHEMA` | `false` |

  Never commit these; Railway variables are the only copy.

- [ ] Deploy, watch logs for `alembic upgrade head` output, then check
  `https://<service>.up.railway.app/health` returns `{"status":"ok"}` and the
  garden catalog seeded (e.g. `GET /garden/species` returns rows).

---

## Phase 3 — Vercel (Vue SPA)

- [ ] Import the repo, **root directory `vue-project`**, framework preset Vite,
  build `npm run build`, output `dist`, Node 22 (matches `engines`).
- [x] **`vue-project/vercel.json`** — SPA history fallback plus the header
  Firebase popup sign-in needs (already set by `vite.config.ts` for dev/preview):

  ```json
  {
    "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }],
    "headers": [
      {
        "source": "/(.*)",
        "headers": [
          { "key": "Cross-Origin-Opener-Policy", "value": "same-origin-allow-popups" }
        ]
      }
    ]
  }
  ```

- [ ] **Environment variables** (Vercel → Settings → Environment Variables,
  Production + Preview):

  | Variable | Value |
  | --- | --- |
  | `VITE_API_BASE_URL` | `https://<service>.up.railway.app` |
  | `VITE_ASSET_BASE_URL` | R2 public origin, e.g. `https://assets.example.com` (empty until Phase 4) |
  | `VITE_FIREBASE_*` | same public web config as local `.env` |

  Vite bakes every `VITE_*` value at **build time** — changing one requires a
  new deployment, not just a restart.

- [ ] **Firebase console → Authentication → Settings → Authorized domains**:
  add the Vercel production domain (and preview domain if you sign in there).
  Missing entries fail the Google popup with `auth/unauthorized-domain`.

- [ ] Cross-site cookies are not needed: the SPA authenticates with a Bearer
  token (`src/lib/http.ts`), not the `session` cookie from `/auth/session`, so
  `COOKIE_SECURE=true` with `SameSite=Lax` on a different site is fine.

---

## Phase 4 — Garden GLB models on Cloudflare R2

The DB and `garden_seed/garden_catalog.json` keep **relative**
`/garden/models/...` paths; only the frontend base URL changes in production.

Code side — done:

- [x] `vue-project/src/lib/assets.ts` — `joinAssetUrl` / `assetUrl` prefix
  relative paths with `VITE_ASSET_BASE_URL`, leave absolute URLs untouched.
- [x] Resolution wired into every loader: `GltfModelViewer.vue`,
  `lib/garden-thumbnails.ts`, `GardenPersonalPlot.vue` (tree + pet).
- [x] `VITE_ASSET_BASE_URL` documented in `env.d.ts`, `.env.example`,
  `vue-project/README.md`.
- [x] `server/scripts/sync_r2_assets.py` — boto3 uploader (dry-run, size skip,
  `model/gltf-binary`, `Cache-Control: immutable`, optional public HEAD check);
  keys mirror the public path (`garden/models/...`).
- [x] `R2_*` template vars in `server/.env.example`; `boto3` in the server dev
  dependency group.
- [x] `vue-project/src/__tests__/assets.spec.ts` (5 tests).

Infrastructure side — to do:

- [ ] Create the R2 bucket, attach a **public custom domain** (or the `r2.dev`
  development URL for a trial) and allow `GET`/`HEAD` from the app origin in the
  bucket CORS policy — the GLB loader uses `fetch`, so the browser enforces it.
- [ ] Fill `server/.env` with `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`,
  `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`, `R2_PUBLIC_BASE_URL`.
- [ ] Dry-run (expect ~397 files / 49.0 MiB), then upload:

  ```sh
  cd server
  uv run python scripts/sync_r2_assets.py --dry-run
  uv run python scripts/sync_r2_assets.py
  ```

- [ ] Verify one object over the public domain, e.g.
  `curl -I https://assets.example.com/garden/models/<file>.glb` returns `200`
  with `content-type: model/gltf-binary`.
- [ ] Set `VITE_ASSET_BASE_URL` in Vercel and redeploy; confirm the garden,
  shop and home screens render models (no 404s in the network tab).
- [ ] Only then remove the 49 MB from the repo:
  `git rm -r vue-project/public/garden/models`. Keep
  `public/garden/data/*.json` — it is fetched from the app origin.

Known R2 caveats:

- Presigned URLs only work against the S3 API host, not the public custom
  domain. The uploader therefore uses upload credentials, not presigning.
- The public custom domain needs a Cloudflare **zone** in the same account; the
  `r2.dev` URL is rate-limited and not for real traffic.

---

## Verification checklist

- [ ] `cd server && uv run alembic upgrade head && uv run alembic check` on a
  fresh Neon branch (create one, verify, delete it — no risk to production).
- [ ] `/health` is green on Railway and the deploy logs show no startup errors.
- [ ] `GET /reminders`, `GET /garden/species` and a login round-trip work against
  the deployed API.
- [ ] Vercel build succeeds; the SPA boots, sign-in works (no COOP warning in
  the console), and API calls hit the Railway origin rather than localhost.
- [ ] Garden models load from R2 with 200s; local `public/garden/models` removed
  only after that.
- [ ] CI stays green on `master`.

## Rollback

- **API**: Railway keeps previous deployments — redeploy the last good one.
- **Schema**: migrations run pre-deploy, so a bad migration fails before traffic
  moves. Use a Neon branch for risky migrations; production data is untouched
  until the branch is merged.
- **SPA**: Vercel → Deployments → *Promote* the previous build.
- **Assets**: keep `public/garden/models` in git until R2 is confirmed; reverting
  is deleting `VITE_ASSET_BASE_URL` and redeploying.

## Open risks

- Neon **cold starts**: a scale-to-zero branch adds ~0.5 s to the first query;
  the API pool's `pool_pre_ping` absorbs it, but the first request after idle
  can be slow.
- **Two URLs**: pooled vs direct is easy to mix up — Alembic fails loudly on the
  pooled host (`prepared statement` errors), so keep the direct URL in the
  pre-deploy command explicitly.
- **Shared model paths**: any new catalog entry must be uploaded to R2 too; the
  sync script is the only uploader, so re-run it after seed changes.
- **Vite env baking**: a wrong `VITE_API_BASE_URL` in Preview builds silently
  points preview deploys at production (or localhost if unset).
