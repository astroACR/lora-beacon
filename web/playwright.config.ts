import { mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';

// Las pruebas corren contra el servidor real (FastAPI sirviendo web/dist), como la laptop del PM.
//
// * webServer: el servidor SIN --demo, en un puerto propio, con una BD de prueba (ui-prueba.db en la carpeta temporal)
//   que scripts/sembrar_equipos.py recrea con wearables ficticios (no hay ingesta real hasta P8).
// * Las pruebas en modo demo levantan su propio servidor (tests/servidor.ts), cada uno con su BD.
// * Mapas: los servidores de prueba usan una carpeta de mapas que no existe (grilla UTM), salvo las
//   pruebas de P6 (mapa.spec.ts), que generan un mapa sintético en una carpeta temporal.
// * C-059: la BD del servidor sin --demo y la carpeta sin mapas van a una carpeta temporal, no a data/.
const PUERTO = 8765;
const TEMP_PW = path.join(tmpdir(), 'lora-beacon-pw');
mkdirSync(TEMP_PW, { recursive: true });
const BD = path.join(TEMP_PW, 'ui-prueba.db');

export default defineConfig({
  testDir: './tests',
  fullyParallel: true,
  workers: process.env.CI ? 2 : 3,
  expect: { timeout: 10_000 },
  reporter: 'list',
  timeout: 90_000,
  use: {
    baseURL: `http://127.0.0.1:${PUERTO}`,
    viewport: { width: 1280, height: 800 },
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: { width: 1280, height: 800 } } }],
  webServer: {
    command:
      `npm run build && uv run --no-sync --offline --project ../server python ../scripts/sembrar_equipos.py --bd "${BD}" --recrear` +
      ` && uv run --no-sync --offline --project ../server lora-beacon --puerto ${PUERTO} --bd "${BD}" --mapas "${path.join(TEMP_PW, 'sin-mapas')}"`,
    url: `http://127.0.0.1:${PUERTO}/`,
    reuseExistingServer: false,
    timeout: 180_000,
  },
});
