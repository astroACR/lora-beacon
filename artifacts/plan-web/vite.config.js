import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'

// Las páginas viven en artifacts/ como HTML autocontenido (CSS y JS en línea).
// Este proyecto solo las sirve en desarrollo y las empaqueta en dist/.
const PAGES = fileURLToPath(new URL('..', import.meta.url))
const page = (name) => fileURLToPath(new URL(`../${name}`, import.meta.url))
const HOME = '/plan-beacons-bomberos.html'

// No hay index.html: la raíz redirige al plan.
const redirectHome = {
  name: 'redirect-home',
  configureServer(s) { s.middlewares.use(redirect) },
  configurePreviewServer(s) { s.middlewares.use(redirect) },
}
function redirect(req, res, next) {
  if (req.url !== '/' && req.url !== '/index.html') return next()
  res.writeHead(302, { Location: HOME })
  res.end()
}

export default defineConfig({
  root: PAGES,
  cacheDir: fileURLToPath(new URL('./node_modules/.vite', import.meta.url)),
  plugins: [redirectHome],
  server: { open: HOME, fs: { strict: true } },
  build: {
    outDir: fileURLToPath(new URL('./dist', import.meta.url)),
    emptyOutDir: true,
    // Navegadores con light-dark() nativo: así el minificador no reescribe los temas.
    cssTarget: ['chrome123', 'edge123', 'firefox120', 'safari17.5'],
    rollupOptions: {
      input: {
        plan: page('plan-beacons-bomberos.html'),
        maqueta: page('maqueta-ci.html'),
      },
    },
  },
})
