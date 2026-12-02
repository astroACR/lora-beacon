# scripts/: utilidades de desarrollo

- `dev.ps1` y `start.ps1`: arranque en desarrollo (servidor con recarga + Vite) y en operación.
- `sembrar_equipos.py`: registra wearables ficticios (por defecto LB-01 a LB-05, sin node_id) en una BD de prueba de `data/`, para probar el enlace previo sin `--demo` mientras no exista la ingesta real (P8). Lo usa `web/playwright.config.ts`. Nunca escribe fuera de `data/` ni recrea `data/lora_beacon.db`.

  ```powershell
  uv run --project server python scripts/sembrar_equipos.py --bd data/ui-prueba.db --recrear
  ```

- `generar_mapa.py`: genera el mapa offline de una zona en `maps/` (P6, D85). Recorta OpenStreetMap (Protomaps) y el relieve (Mapterhorn) con la herramienta `pmtiles`. Uso y licencias en `maps/README.md`.
- `mapa_sintetico.py`: escribe un mapa sintético (sin datos reales ni internet) alrededor del escenario simulado. Lo usan las pruebas de P6 (`web/tests/mapa.spec.ts`).

Pendientes:

- Escenarios de simulación (20 bomberos, maydays en serie, cortes del gateway) para el banco G1.
- Medición de latencia de mayday del lado del servidor (recepción → interfaz).
