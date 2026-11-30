import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

/**
 * Le dossier de developpement impose que React et l'API soient servis sur la
 * **meme origine** : c'est la condition pour que le cookie de session Django
 * et le jeton CSRF circulent normalement.
 *
 * En developpement, le serveur Vite relaie donc /api/ et /media/ vers Django.
 * En exploitation, c'est Nginx qui sert le build et relaie /api/ vers Gunicorn.
 */
export default defineConfig({
    plugins: [react()],
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: process.env.VITE_BACKEND_URL ?? 'http://127.0.0.1:8000',
                changeOrigin: false,
            },
            '/media': {
                target: process.env.VITE_BACKEND_URL ?? 'http://127.0.0.1:8000',
                changeOrigin: false,
            },
        },
    },
})
