# vue-project

This template should help get you started developing with Vue 3 in Vite.

## Recommended IDE Setup

[VS Code](https://code.visualstudio.com/) + [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar) (and disable Vetur).

## Recommended Browser Setup

- Chromium-based browsers (Chrome, Edge, Brave, etc.):
  - [Vue.js devtools](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd)
  - [Turn on Custom Object Formatter in Chrome DevTools](http://bit.ly/object-formatters)
- Firefox:
  - [Vue.js devtools](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/)
  - [Turn on Custom Object Formatter in Firefox DevTools](https://fxdx.dev/firefox-devtools-custom-object-formatters/)

## Type Support for `.vue` Imports in TS

TypeScript cannot handle type information for `.vue` imports by default, so we replace the `tsc` CLI with `vue-tsc` for type checking. In editors, we need [Volar](https://marketplace.visualstudio.com/items?itemName=Vue.volar) to make the TypeScript language service aware of `.vue` types.

## Firebase authentication setup

Sign-in uses Firebase Authentication. The browser gets a Firebase ID token, then
exchanges it once at `POST /auth/firebase` for the API's own access/refresh pair;
after that the API never calls Firebase per request.

### 1. Web config

Copy `.env.example` to `.env` and fill in the values from the Firebase console →
**Project settings → General → Your apps**. Only `VITE_`-prefixed variables reach
the browser.

| Variable | Purpose |
| --- | --- |
| `VITE_API_BASE_URL` | FastAPI origin, e.g. `http://localhost:8000` |
| `VITE_ASSET_BASE_URL` | Public R2 origin for garden GLBs; empty serves `public/` |
| `VITE_FIREBASE_API_KEY` | Web API key; also gates the whole auth UI |
| `VITE_FIREBASE_AUTH_DOMAIN` | `<project>.firebaseapp.com`; needed for the OAuth popup |
| `VITE_FIREBASE_PROJECT_ID` | Firebase project id |
| `VITE_FIREBASE_STORAGE_BUCKET` | `<project>.firebasestorage.app` |
| `VITE_FIREBASE_MESSAGING_SENDER_ID` | Sender id from the app config |
| `VITE_FIREBASE_APP_ID` | Firebase app id |

These values are public — the API key is not a secret. `src/firebase.ts` falls
back to the `quicktodo-qt` project when a variable is missing, so a typo in one
value can silently point at the wrong project; check `projectId` in the console
if tokens are rejected.

### 2. Enable sign-in providers

Firebase console → **Authentication → Sign-in method**:

- **Google** — enable it (pick a support email) for *Continue with Google*.
- **Email/Password** — enable it for the email form.

A disabled provider answers `OPERATION_NOT_ALLOWED`; the page surfaces this as
"Google sign-in is disabled for this Firebase project" or "Email sign-in is
disabled for this Firebase project".

### 3. Authorized domains

**Authentication → Settings → Authorized domains** must list every host that
serves the app, not just the API:

- `localhost` (Vite dev server)
- `quicktodo-qt.firebaseapp.com` and `quicktodo-qt.web.app` (Firebase Hosting)
- your production domain, e.g. `app.example.com`

An unlisted host fails the popup with `auth/unauthorized-domain`.

### 4. Cross-Origin-Opener-Policy

Firebase's popup sign-in polls `window.closed` on the Google window. The page
must be served with:

```
Cross-Origin-Opener-Policy: same-origin-allow-popups
```

`vite.config.ts` sets it for `dev` and `preview`. A production host must send the
same header (for Firebase Hosting, `firebase.json` → `hosting.headers`), or the
popup callback never resolves and the console shows "Cross-Origin-Opener-Policy
policy would block the window.closed call".

### 5. API side

`server/.env` needs `DATABASE_URL`, `FIREBASE_CREDENTIALS` (path to the service
account JSON), and optionally `CORS_ORIGINS`. `CORS_ORIGINS` defaults to
`http://localhost:3000`; it must include the app's origin or the browser blocks
every request before auth even runs.

### Verifying the setup

With the app and API running, `npm run test:smoke` checks the COOP and CORS
headers described above and exits non-zero, printing the expected vs actual
value, when either is missing.

### Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `OPERATION_NOT_ALLOWED` | Provider disabled in Firebase | Enable it under Sign-in method |
| `auth/unauthorized-domain` | App host not authorized | Add the host to Authorized domains |
| `auth/popup-blocked` | Browser blocked the popup | Allow popups for the site |
| COOP / `window.closed` warning | Missing `same-origin-allow-popups` header | Set it on the host serving the app |
| `ERR_NAME_NOT_RESOLVED ... /auth/firebase` | Bad `VITE_API_BASE_URL` | Point it at the real API origin |
| 401 `Invalid ID token` after Google | API key/app id from another project | Re-copy the web config |
| 401 on a fresh token; server logs "Token used too early" | API host clock runs ahead of Firebase | Sync the host clock; `token_clock_skew_seconds` (default 15s) absorbs small drift |

## Garden models on Cloudflare R2

Garden GLBs live in `public/garden/models` during local development. Production
serves the same paths from R2, so the relative `model_path` values in Postgres
and `garden_seed/` never change.

1. Create an R2 bucket and attach a public custom domain (or the `r2.dev`
   development URL for a trial run). Allow `GET` and `HEAD` from the app origin
   in the bucket's CORS policy; the GLB loader uses `fetch`.
2. Put the R2 credentials in `server/.env`: `R2_ACCOUNT_ID`,
   `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` and
   `R2_PUBLIC_BASE_URL`.
3. Dry-run, then upload:

   ```sh
   cd server
   uv run python scripts/sync_r2_assets.py --dry-run
   uv run python scripts/sync_r2_assets.py
   ```

4. Set `VITE_ASSET_BASE_URL=https://assets.example.com` in the build
   environment and redeploy. Vite bakes the value at build time, so a change
   needs a new build.
5. Once the deployed app renders models from R2, remove the 49 MB from the
   repository (`git rm -r vue-project/public/garden/models`). Keep the data
   JSON in `public/garden/data`; it is fetched from the app origin.

`src/lib/assets.ts` prefixes relative paths with this base and leaves absolute
URLs untouched. Loading happens in `GltfModelViewer`, `GardenModelThumb` and
`GardenPersonalPlot`, so every screen resolves paths the same way.

### Background reminder pushes

While the app is open, reminders poll from the API every 20 seconds. To also
receive them when the app is closed, enable Cloud Messaging:

1. Firebase console → **Project settings → Cloud Messaging → Web Push
   certificates** → *Generate key pair*.
2. Put the public key in `VITE_FIREBASE_VAPID_KEY` (copy `.env.example`).
3. Serve the app over HTTPS (or `localhost`). Service workers and Push are not
   available on plain HTTP.

On first sign-in the app registers `firebase-messaging-sw.js`; saving a new
reminder asks for notification permission and stores the FCM token against the
install (`POST /devices`). The server pushes due reminders on its own schedule
(`REMINDER_DISPATCH_SECONDS`) and marks them delivered exactly once, sharing
that state with the in-app poll. Users who deny permission keep the in-app
alerts only. Without a VAPID key the push code stays dormant.

## Customize configuration

See [Vite Configuration Reference](https://vite.dev/config/).

## Project Setup

```sh
npm install
```

### Compile and Hot-Reload for Development

```sh
npm run dev
```

### Type-Check, Compile and Minify for Production

```sh
npm run build
```

### Run Unit Tests with [Vitest](https://vitest.dev/)

```sh
npm run test:unit
```
