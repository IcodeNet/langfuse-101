import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vitejs.dev/config/
export default defineConfig({
    base: process.env.GITHUB_PAGES === 'true' ? '/langfuse-101/' : '/',
    plugins: [
        react(),
        tailwindcss(),
    ],
    server: {
        fs: {
            allow: ['..', '../..'],
        },
    },
})