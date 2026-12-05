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
    host: true,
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
  build: {
    rollupOptions: {
      output: {
        // three ships its core and renderer as separate modules. Keeping them
        // in separate chunks stops the 3D code from becoming one oversized
        // blob and lets the core stay cached when the renderer changes.
        manualChunks(id) {
          if (!id.includes('node_modules/three/')) return
          return /[\\/]three[\\/]build[\\/]three\.core\./.test(id) ? 'three-core' : 'three'
        },
      },
    },
  },
})
