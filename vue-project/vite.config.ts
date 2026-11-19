import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// Firebase's popup sign-in polls `window.closed` on the Google popup. Without
// this header the browser severs the opener link and the callback never fires.
// Set the same header wherever the built app is hosted.
const crossOriginOpenerHeaders = {
  'Cross-Origin-Opener-Policy': 'same-origin-allow-popups',
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    tailwindcss(),
    vue(),
    vueDevTools(),
  ],
  server: {
    port: 3000,
    headers: crossOriginOpenerHeaders,
  },
  preview: {
    headers: crossOriginOpenerHeaders,
  },
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
