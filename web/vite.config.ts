import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import tailwindcss from '@tailwindcss/vite';

// En desarrollo, Vite reenvía /api al servidor local. El puerto sale de config/parametros.toml
// ([servidor].puerto) para no repetir el número; LB_API lo sobrescribe.
function apiLocal(): string {
  if (process.env.LB_API) return process.env.LB_API;
  const toml = readFileSync(new URL('../config/parametros.toml', import.meta.url), 'utf-8');
  const servidor = toml.split(/^\[servidor\]\s*$/m)[1] ?? '';
  const puerto = /^\s*puerto\s*=\s*(\d+)/m.exec(servidor)?.[1];
  if (!puerto) throw new Error('config/parametros.toml: falta [servidor].puerto');
  return `http://127.0.0.1:${puerto}`;
}

export default defineConfig({
  plugins: [tailwindcss(), svelte()],
  server: {
    proxy: { '/api': { target: apiLocal() } },
  },
});
