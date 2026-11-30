import { defineConfig, devices } from '@playwright/test';

// Las pruebas corren contra el servidor real (FastAPI sirviendo web/dist), como la laptop del PM.
// Puerto propio para no chocar con un servidor de desarrollo abierto.
const PUERTO = 8765;

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  reporter: 'list',
  use: {
    baseURL: `http://127.0.0.1:${PUERTO}`,
    viewport: { width: 1280, height: 800 },
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } } }],
  webServer: {
    command: `npm run build && uv run --project ../server lora-beacon --puerto ${PUERTO}`,
    url: `http://127.0.0.1:${PUERTO}/`,
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
