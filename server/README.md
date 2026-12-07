# server/: servidor local (laptop del puesto de mando)

Python 3.12 + FastAPI + SQLite (aiosqlite). Lee el nodo gateway por puerto serie (`meshtastic`), corre el motor de estados, guarda todo en SQLite y sirve la interfaz web (`web/dist`) y la API (REST + SSE) por la red WiFi local, sin internet.

| Carpeta                 | Contenido                                                                                                                                                                                                                                                                 | Requisitos                          |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------- |
| `lora_beacon/ingest/` | `EventoRadio` normalizado, fuentes de eventos (simulador; adaptador serie Meshtastic en P8), `puerto_privado.py` (puerto 300 y formato 1 de `proto/lorabeacon.proto`; el decodificador llega en P8) y el procesador: cola → `evento` → alarmas → motor → foto | SW-DAT-01, SW-INT-02, SIS-INT-03    |
| `lora_beacon/engine/` | Motor de estados (`motor.py`) y foto del estado (`foto.py`): funciones puras, sin E/S y con reloj inyectado                                                                                                                                                           | SW-CON-03, SIS-CON-01 a 11          |
| `lora_beacon/db/`     | Conexión, repositorios y `migrations/` (SQL numerado, `PRAGMA user_version`)                                                                                                                                                                                         | Anexo B3, SW-DAT-02                 |
| `lora_beacon/api/`    | REST + SSE (contrato B4): foto como entidades, difusión con seq y `Last-Event-ID`, salud del enlace, acciones con `X-Perfil` y `/api/demo/*`. Desde P5b, `GET /api/version`, CORS y mDNS                                                                         | Anexo B4, SW-UI-08, SIS-INT-03, D40 |
| `lora_beacon/export/` | SCI 211, SCI 204, registro completo y registro de despliegues en CSV (P7)                                                                                                                                                                                                 | SIS-DAT-02, SW-DAT-03, D58          |
| `lora_beacon/geo/`    | Distancia entre posiciones (regla E4) y conversión lat/lon → UTM WGS-84 con la zona de `[geo]`                                                                                                                                                                        | SIS-UBI-07, D36                     |
| `tests/`              | pytest                                                                                                                                                                                                                                                                    | —                                  |

La base de datos vive en `data/lora_beacon.db` (ignorada por git: contiene datos personales de voluntarios). El servidor la crea o la migra al arrancar (`--bd` usa otra ruta).

## Datos (`lora_beacon/db/`)

- `migrations/NNNN_nombre.sql`: esquema versionado con `PRAGMA user_version` (SW-DAT-02). Nunca edites una migración publicada: agrega la siguiente. Las reglas están en `migraciones.py`, y `tests/test_db_migraciones.py` comprueba sin cambios que cada migración nueva conserve las filas.
- `conexion.py`: modo WAL, un solo escritor (`async with bd.escribir() as tx:`, transacción atómica) y un lector de solo lectura (`bd.lector`).
- Repositorios: `personal` (bomberos, dispositivos, historial de node_id), `incidentes` (incidente y asignaciones), `eventos`, `alarmas` (ciclo de D31), `cuadrillas` (con orden, D57, y despliegues, D56, D58, D59) y `bitacora`. Reciben la hora como argumento (reloj inyectado). Las acciones de un operador exigen el perfil y escriben su entrada en la bitácora dentro de la misma transacción.

## Cómo correrlo

Requiere `uv` (`winget install astral-sh.uv`) y Python 3.12. Desde `server/`:

```powershell
uv sync                    # crea .venv con las dependencias de uv.lock
uv run pytest              # pruebas
uv run lora-beacon         # sirve web/dist y la API en el puerto de config/parametros.toml
uv run lora-beacon --recargar   # desarrollo: reinicia al cambiar el código
uv run lora-beacon --demo  # DATOS SIMULADOS: escenario de la maqueta en data/demo.db (se recrea al arrancar)
uv run lora-beacon --demo --bd ../data/demo-pw1.db   # otra BD demo (solo data/demo-*.db; la usan las pruebas de la interfaz)
```

Sin `--demo` el servidor no da de alta equipos (la ingesta real llega en P8). Para probar el enlace previo, `scripts/sembrar_equipos.py` registra wearables ficticios en una BD de prueba de `data/`:

```powershell
uv run python ../scripts/sembrar_equipos.py --bd ../data/ui-prueba.db --recrear
uv run lora-beacon --bd ../data/ui-prueba.db
```

Desde la raíz, `scripts\start.ps1` (compila la interfaz si falta y arranca el servidor) y `scripts\dev.ps1` (servidor con recarga + Vite).

## Motor e ingesta (`lora_beacon/engine/`, `lora_beacon/ingest/`)

- `engine/motor.py`: `aplicar(nodo, evento)` acumula lo que se sabe de cada node_id y `calcular(nodo, alarmas, p, ahora)` da el estado mostrado (D43), las insignias y las edades. Reglas E1–E6 del plan (sección 5), D42 y D53–D55. El mayday sale de las alarmas de la BD (D50 vive en `db/alarmas.py`).
- `engine/foto.py`: une el motor con el personal, las cuadrillas y las alarmas; es lo que P3 entrega en `GET /api/estado`.
- `ingest/procesador.py`: consume la cola, guarda cada lote en `evento`, aplica D50 y D51, y reevalúa cada `[servidor].periodo_evaluacion_s` (SIS-CON-01).
- `ingest/simulador.py` y `ingest/escenario_maqueta.py`: 20 bomberos, 2 repetidores y el gateway de la maqueta, deterministas, con inyecciones para `/api/demo/*` (P3).

Parámetros: `config/parametros.toml` (tabla 4.1 de la ERS), cargados y validados por `lora_beacon/config.py`. La carga es estricta: una clave faltante o desconocida detiene el arranque.

Plan y fases: `docs/plan-prototipo-ci.md`.

## API (`lora_beacon/api/`)

Rutas en `docs/plan-prototipo-ci.md`, sección 7. Resumen:

- `GET /api/estado`: la foto como mapa `clave → entidad` (`incidente`, `salud`, `bombero:…`, `cuadrilla:…`, `alarma:…`, `sin_enlazar:…`, `no_identificado:…`, `infra:…`), con `seq`, `instancia`, `ahora` y los parámetros que muestra la interfaz. Las entidades llevan horas, no edades: la interfaz calcula la antigüedad contra `ahora`. Cada bombero trae además sus `avisos_enlace` (sin reporte, batería baja, clave del gateway), los mismos que responde `POST /api/enlaces`.
- `GET /api/eventos` (SSE): `cambios` con `id: <instancia>:<seq>` (`upsert` y `quitar`), `foto` al conectar sin id o cuando el historial no cubre lo pendiente, y `pulso` cada `[servidor].pulso_sse_s`. Al reconectar, el navegador manda `Last-Event-ID` solo (también vale `?desde=`).
- `GET /api/salud`: enlace gateway–servidor (SIS-INT-03).
- Acciones (`POST`, `PATCH`, `PUT`): exigen la cabecera `X-Perfil` (`ci`, `ayudante_general` u `operador_rf`) y quedan en la bitácora (`GET /api/bitacora`). Errores: `{"detail": {"codigo", "mensaje"}}`.
- `/api/demo/*`: solo con `--demo` (DATOS SIMULADOS).

Ejemplo con el modo demo corriendo:

```powershell
curl.exe -N http://127.0.0.1:8000/api/eventos                     # flujo SSE
curl.exe -X POST http://127.0.0.1:8000/api/demo/gateway/cortar    # el SSE informa "sin enlace"
curl.exe -X POST -H "X-Perfil: ci" http://127.0.0.1:8000/api/alarmas/1/reconocer
```
