# server/: servidor local (laptop del puesto de mando)

Python 3.12 + FastAPI + SQLite (aiosqlite). Lee el nodo gateway por puerto serie (`meshtastic`), corre el motor de estados, guarda todo en SQLite y sirve la interfaz web (`web/dist`) y la API (REST + SSE) por la red WiFi local, sin internet.

| Carpeta | Contenido | Requisitos |
|---|---|---|
| `lora_beacon/ingest/` | `EventoRadio` normalizado, fuentes de eventos (simulador; adaptador serie Meshtastic en P8), `puerto_privado.py` (PROVISORIO) y el procesador: cola → `evento` → alarmas → motor → foto | SW-DAT-01, SW-INT-02, SIS-INT-03 |
| `lora_beacon/engine/` | Motor de estados (`motor.py`) y foto del estado (`foto.py`): funciones puras, sin E/S y con reloj inyectado | SW-CON-03, SIS-CON-01 a 11 |
| `lora_beacon/db/` | Conexión, repositorios y `migrations/` (SQL numerado, `PRAGMA user_version`) | Anexo B3, SW-DAT-02 |
| `lora_beacon/api/` | REST + SSE (contrato B4), `GET /api/version`, CORS para la app de la tablet y anuncio mDNS `_lorabeacon._tcp` (`zeroconf`) | Anexo B4, SW-UI-08, D40 |
| `lora_beacon/export/` | SCI 211, SCI 204 y registro completo CSV | SIS-DAT-02, SW-DAT-03 |
| `lora_beacon/geo/` | Distancia entre posiciones (regla E4) y, desde P3, la conversión lat/lon → UTM WGS-84 | SIS-UBI-07, D36 |
| `tests/` | pytest | — |

La base de datos vive en `data/lora_beacon.db` (ignorada por git: contiene datos personales de voluntarios). El servidor la crea o la migra al arrancar (`--bd` usa otra ruta).

## Datos (`lora_beacon/db/`)

- `migrations/NNNN_nombre.sql`: esquema versionado con `PRAGMA user_version` (SW-DAT-02). Nunca edites una migración publicada: agrega la siguiente. Las reglas están en `migraciones.py`, y `tests/test_db_migraciones.py` comprueba sin cambios que cada migración nueva conserve las filas.
- `conexion.py`: modo WAL, un solo escritor (`async with bd.escribir() as tx:`, transacción atómica) y un lector de solo lectura (`bd.lector`).
- Repositorios: `personal` (bomberos, dispositivos, historial de node_id), `incidentes` (incidente y asignaciones), `eventos`, `alarmas` (ciclo de D31), `cuadrillas` y `bitacora`. Reciben la hora como argumento (reloj inyectado). Las acciones de un operador exigen el perfil y escriben su entrada en la bitácora dentro de la misma transacción.

## Cómo correrlo

Requiere `uv` (`winget install astral-sh.uv`) y Python 3.12. Desde `server/`:

```powershell
uv sync                    # crea .venv con las dependencias de uv.lock
uv run pytest              # pruebas
uv run lora-beacon         # sirve web/dist y la API en el puerto de config/parametros.toml
uv run lora-beacon --recargar   # desarrollo: reinicia al cambiar el código
uv run lora-beacon --demo  # DATOS SIMULADOS: escenario de la maqueta en data/demo.db (se recrea al arrancar)
```

Desde la raíz, `scripts\start.ps1` (compila la interfaz si falta y arranca el servidor) y `scripts\dev.ps1` (servidor con recarga + Vite).

## Motor e ingesta (`lora_beacon/engine/`, `lora_beacon/ingest/`)

- `engine/motor.py`: `aplicar(nodo, evento)` acumula lo que se sabe de cada node_id y `calcular(nodo, alarmas, p, ahora)` da el estado mostrado (D43), las insignias y las edades. Reglas E1–E6 del plan (sección 5), D42 y D53–D55. El mayday sale de las alarmas de la BD (D50 vive en `db/alarmas.py`).
- `engine/foto.py`: une el motor con el personal, las cuadrillas y las alarmas; es lo que P3 entrega en `GET /api/estado`.
- `ingest/procesador.py`: consume la cola, guarda cada lote en `evento`, aplica D50 y D51, y reevalúa cada `[servidor].periodo_evaluacion_s` (SIS-CON-01).
- `ingest/simulador.py` y `ingest/escenario_maqueta.py`: 20 bomberos, 2 repetidores y el gateway de la maqueta, deterministas, con inyecciones para `/api/demo/*` (P3).

Parámetros: `config/parametros.toml` (tabla 4.1 de la ERS), cargados y validados por `lora_beacon/config.py`. La carga es estricta: una clave faltante o desconocida detiene el arranque.

Plan y fases: `docs/plan-prototipo-ci.md`.
