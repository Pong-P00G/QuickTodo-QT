/* Firebase Cloud Messaging service worker for background reminder pushes.
 *
 * The web config is passed as query parameters when the page registers this
 * worker, so the same build can point at another Firebase project without a
 * rebuild. Notification payloads sent with a `notification` block are shown by
 * the messaging SDK automatically; no extra onBackgroundMessage handler is
 * needed.
 */
importScripts('https://www.gstatic.com/firebasejs/12.19.0/firebase-app-compat.js')
importScripts('https://www.gstatic.com/firebasejs/12.19.0/firebase-messaging-compat.js')

const params = new URLSearchParams(self.location.search)
const config = {
  apiKey: params.get('apiKey'),
  authDomain: params.get('authDomain'),
  projectId: params.get('projectId'),
  storageBucket: params.get('storageBucket'),
  messagingSenderId: params.get('messagingSenderId'),
  appId: params.get('appId'),
}

if (config.apiKey && config.projectId && config.messagingSenderId && config.appId) {
  firebase.initializeApp(config)
  firebase.messaging()
}
