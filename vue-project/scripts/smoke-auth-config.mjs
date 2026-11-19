#!/usr/bin/env node
// Smoke-checks the two headers that silently break sign-in when they are missing:
//   - the app must send  Cross-Origin-Opener-Policy: same-origin-allow-popups
//   - the API must send  Access-Control-Allow-Origin for the app's origin
//
// These can only be verified against running servers, so this is a script rather
// than a unit test. Run it with the dev servers up:
//
//   npm run test:smoke
//   APP_URL=http://localhost:3000 API_URL=http://localhost:8000 npm run test:smoke
//
// Exits 1 with a loud FAIL line for each missing header.

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const here = path.dirname(fileURLToPath(import.meta.url))
const projectRoot = path.resolve(here, '..')

function envValue(name) {
  for (const file of ['.env', '.env.example']) {
    try {
      const source = fs.readFileSync(path.join(projectRoot, file), 'utf8')
      const match = source.match(new RegExp(`^\\s*${name}\\s*=\\s*["']?([^"'\\r\\n]+)`, 'm'))
      if (match) return match[1].trim()
    } catch {
      // Missing file: fall through to the next source.
    }
  }
  return undefined
}

const APP_URL = (process.env.APP_URL ?? 'http://localhost:3000').replace(/\/+$/, '')
const API_URL = (process.env.API_URL ?? envValue('VITE_API_BASE_URL') ?? 'http://localhost:8000').replace(
  /\/+$/,
  '',
)
const APP_ORIGIN = process.env.APP_ORIGIN ?? new URL(APP_URL).origin

const failures = []
let checks = 0

function pass(name, detail) {
  checks += 1
  console.log(`  PASS  ${name}${detail ? ` — ${detail}` : ''}`)
}

function fail(name, expected, actual) {
  checks += 1
  failures.push(name)
  console.log(`  FAIL  ${name}`)
  console.log(`        expected: ${expected}`)
  console.log(`        actual:   ${actual}`)
}

async function request(url, init = {}) {
  try {
    return await fetch(url, { ...init, signal: AbortSignal.timeout(8000) })
  } catch (error) {
    return { unreachable: true, error }
  }
}

console.log(`Auth config smoke test\n  app: ${APP_URL} (origin ${APP_ORIGIN})\n  api: ${API_URL}\n`)

// --- 1. App is up and sends the COOP header ---------------------------------
console.log('App host')
const appResponse = await request(APP_URL)
if (appResponse.unreachable) {
  fail(
    'app server is reachable',
    `a response from ${APP_URL}`,
    `${appResponse.error?.name ?? 'error'}: ${appResponse.error?.message ?? 'cannot connect'} (is \`npm run dev\` running?)`,
  )
} else {
  pass('app server is reachable', `status ${appResponse.status}`)

  const coop = appResponse.headers.get('cross-origin-opener-policy')
  if (coop === 'same-origin-allow-popups') {
    pass('Cross-Origin-Opener-Policy', coop)
  } else {
    fail(
      'Cross-Origin-Opener-Policy',
      'same-origin-allow-popups',
      coop ?? 'header missing (popup sign-in will hang on window.closed)',
    )
  }
}

// --- 2. API is up ------------------------------------------------------------
console.log('\nAPI host')
const health = await request(`${API_URL}/health`)
if (health.unreachable) {
  fail(
    'api server is reachable',
    `a response from ${API_URL}/health`,
    `${health.error?.name ?? 'error'}: ${health.error?.message ?? 'cannot connect'} (is the FastAPI server running?)`,
  )
} else if (health.status !== 200) {
  fail('api server is healthy', 'GET /health -> 200', `status ${health.status}`)
} else {
  pass('api server is healthy', 'GET /health -> 200')
}

// --- 3. CORS preflight -------------------------------------------------------
if (!health.unreachable) {
  const preflight = await request(`${API_URL}/auth/firebase`, {
    method: 'OPTIONS',
    headers: {
      Origin: APP_ORIGIN,
      'Access-Control-Request-Method': 'POST',
      'Access-Control-Request-Headers': 'content-type',
    },
  })

  const allowOrigin = preflight.headers?.get('access-control-allow-origin')
  if (!preflight.ok) {
    fail(
      'CORS preflight for /auth/firebase',
      `2xx for origin ${APP_ORIGIN}`,
      `status ${preflight.status} (CORSMiddleware missing from server/src/main.py?)`,
    )
  } else if (allowOrigin !== APP_ORIGIN) {
    fail(
      'CORS preflight allow-origin',
      APP_ORIGIN,
      allowOrigin ?? 'header missing (the browser will block every login request)',
    )
  } else {
    pass('CORS preflight for /auth/firebase', `${preflight.status}, allow-origin ${allowOrigin}`)
  }

  const credentials = preflight.headers?.get('access-control-allow-credentials')
  if (credentials === 'true') {
    pass('CORS allow-credentials', credentials)
  } else {
    fail('CORS allow-credentials', 'true (session cookie auth)', credentials ?? 'header missing')
  }

  // Headers must also be present on real (error) responses, not just preflight.
  const exchange = await request(`${API_URL}/auth/firebase`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Origin: APP_ORIGIN },
    body: JSON.stringify({ id_token: 'smoke-test.invalid.token' }),
  })
  const realAllowOrigin = exchange.headers?.get('access-control-allow-origin')
  if (realAllowOrigin === APP_ORIGIN) {
    pass('CORS on the /auth/firebase response', `${exchange.status}, allow-origin ${realAllowOrigin}`)
  } else {
    fail(
      'CORS on the /auth/firebase response',
      APP_ORIGIN,
      realAllowOrigin ?? 'header missing',
    )
  }
}

// --- Summary -----------------------------------------------------------------
console.log('')
if (failures.length) {
  console.error(`SMOKE TEST FAILED — ${failures.length} of ${checks} checks failed:`)
  for (const name of failures) console.error(`  - ${name}`)
  console.error('\nSign-in will not work in the browser until these are fixed.')
  process.exit(1)
}

console.log(`SMOKE TEST PASSED — ${checks}/${checks} checks passed.`)
