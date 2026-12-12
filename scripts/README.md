# scripts/: utilidades de desarrollo

- `dev.ps1` y `start.ps1`: arranque en desarrollo (servidor con recarga + Vite) y en operación.
- `sembrar_equipos.py`: registra wearables ficticios (por defecto LB-01 a LB-05, sin node_id) en una BD de prueba de `data/`, para probar el enlace previo sin `--demo` mientras no exista la ingesta real (P8). Lo usa `web/playwright.config.ts`. Nunca escribe fuera de `data/` ni recrea `data/lora_beacon.db`.

  ```powershell
  uv run --project server python scripts/sembrar_equipos.py --bd data/ui-prueba.db --recrear
  ```

- `configurar_nodo.py`: aprovisiona y verifica un nodo Meshtastic (`wearable`, `repetidor`, `gateway`) desde `config/nodos/*.toml` + `config/canal.local.toml` (o `LORA_BEACON_PSK`), fuerza `rebroadcast_mode = ALL` en repetidores, bloquea configuraciones `> 27 dBm EIRP` (`FMEA-03`) y actualiza `config/nodos/inventario.csv` (`FW1`, `D72`).

  ```powershell
  uv run --project server python scripts/configurar_nodo.py --modo wearable --etiqueta LB-01 --dry-run
  ```

- `gateway_virtual.py`: gateway virtual TCP para pruebas de ingesta sin hardware (`P8a`, `T1.2`).
- `generar_mapa.py`: genera el mapa offline de una zona en `maps/` (P6, D85). Recorta OpenStreetMap (Protomaps) y el relieve (Mapterhorn) con la herramienta `pmtiles`. Uso y licencias en `maps/README.md`.
- `generar_satelite.py`: agrega a una zona la imagen satelital Sentinel-2 de 10 m (D87). Necesita rasterio y Pillow solo para este script (`uv run --with`). Uso en `maps/README.md`.
- `mapa_sintetico.py`: escribe un mapa sintético (sin datos reales ni internet, con capa satelital en damero) alrededor del escenario simulado. Lo usan las pruebas de P6 (`web/tests/mapa.spec.ts`).

Pendientes:

- Escenarios de simulación (20 bomberos, maydays en serie, cortes del gateway) para el banco G1.
- Medición de latencia de mayday del lado del servidor (recepción → interfaz).
