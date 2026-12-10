import { initializeApp, type FirebaseApp, type FirebaseOptions } from 'firebase/app'
import { getAuth, GoogleAuthProvider, type Auth } from 'firebase/auth'
import { getMessaging, type Messaging } from 'firebase/messaging'

// The Firebase web config is public, so it can live in the bundle. Env vars win
// so the same build can be pointed at another Firebase project without a code change.
const firebaseConfig: FirebaseOptions = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY ?? 'AIzaSyBw_aBtxwPNySIzhEAxh4h3pKgGLZbSlrQ',
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN ?? 'quicktodo-qt.firebaseapp.com',
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID ?? 'quicktodo-qt',
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET ?? 'quicktodo-qt.firebasestorage.app',
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID ?? '255309033071',
  appId: import.meta.env.VITE_FIREBASE_APP_ID ?? '1:255309033071:web:5aa86376f70b543c22279a',
}

export const firebaseApiKey = firebaseConfig.apiKey
export const firebaseConfigured = Boolean(firebaseApiKey)
export const firebaseWebConfig = firebaseConfig

const app: FirebaseApp | null = firebaseConfigured ? initializeApp(firebaseConfig) : null

let authInstance: Auth | null = null

/**
 * Initialize Firebase Auth on first use, not at module load.
 *
 * `getAuth()` immediately restores any persisted Firebase user and calls
 * `accounts:lookup`. Offline, that lookup rejects as an unhandled promise (the
 * SDK keeps the rejection internal), which surfaced as a console error on every
 * page load. This app keeps its own token pair and only needs the SDK for the
 * OAuth popup, so there is nothing to restore until the user signs in.
 *
 * Returns `null` when no Firebase API key is configured; guard before using it.
 */
export function getFirebaseAuth(): Auth | null {
  if (!app) return null
  if (!authInstance) authInstance = getAuth(app)
  return authInstance
}

let messagingInstance: Messaging | null = null

/** Messaging is only needed for push; browsers without it throw on setup. */
export function getFirebaseMessaging(): Messaging | null {
  if (!app) return null
  if (!messagingInstance) {
    try {
      messagingInstance = getMessaging(app)
    } catch {
      return null
    }
  }
  return messagingInstance
}

export const googleProvider = new GoogleAuthProvider()
googleProvider.setCustomParameters({ prompt: 'select_account' })
