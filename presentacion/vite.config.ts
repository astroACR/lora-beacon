import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

// La presentación importa los tokens U2 directo desde web/ (una sola fuente de verdad para colores y
// estados), así que el servidor de desarrollo necesita leer fuera de esta carpeta.
export default defineConfig({
  plugins: [svelte()],
  server: {
    fs: { allow: ['..'] },
  },
});
