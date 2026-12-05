# Changelog

Todos los cambios relevantes de **LoRa Beacon** se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el versionado usa [SemVer](https://semver.org/lang/es/).
Las decisiones de diseño (`D1–D91+`) y el seguimiento de hitos viven en **Notion** (`LoRa Beacon — Centro de Proyecto`).

## [Unreleased]

### Added
- **Rediseño operativo CBP Peñaflor (`D90–D91`, migración `0004`):**
  - Apertura de incidente no bloqueante (actualiza `D32`), identidad en 3 capas (`node_id` por compañía → caracterización opcional por `numero_servicio` → cuadrilla opcional).
  - Tablas `companias` y `voluntarios` (18 tablas totales en SQLite tras migraciones `0001`–`0004`) y padrón offline sintético (`config/padron_cbp.csv`).
  - `PanelPersonal.svelte` con vista dividida Compañías / Cuadrillas, filtros por especialidad y drag & drop inline.
  - Campo opcional volátil `uint32 numero_servicio = 7` en `Latido` (`proto/lorabeacon.proto`, Formato 1 retrocompatible) y vector `latido_con_numero_servicio` (21 vectores en `proto/vectores/formato1.json`).
- **Estandarización documental y gobernanza:**
  - `CHANGELOG.md`, `SECURITY.md` y CI en `.github/workflows/ci.yml`.
  - Arquitectura visual (`docs/arquitectura.md`), contrato API exportado (`docs/api/openapi.json`) y especificación SSE (`docs/api/sse-eventos.md`).
  - Documentación operativa de campo (`docs/operacion/`): Runbook de Puesto de Mando, guías rápidas para CI y Operador RF, política de privacidad y retención de datos (Ley 21.719), SOP de flasheo y checklist de cuartel.
  - Estándares de Firmware y Hardware: `docs/firmware-confiabilidad.md`, `docs/hardware-fmea.md`, plantillas de ensayo (`docs/plantillas/`) y estructura versionada `hardware/` con `hardware/rev-b/bom.csv`.

### Changed
- Conciliación de enlaces Repo ↔ Notion en 11 documentos (reemplazando referencias obsoletas y archivos migrados).

## [0.8.0] - 2026-12-03

### Added
- **Fase P8a (Ingesta sin hardware):** decodificador protobuf de puerto 300 (`puerto_privado.py`), inventario versionado (`config/nodos/inventario.csv`) y `scripts/gateway_virtual.py`.
- **Fase P5b (App Tablet Android):** proyecto Capacitor en `web/android/`, plugin nativo `LoraBeaconNativoPlugin.java` (mDNS/NSD, keep-awake, audio sin gesto), `/api/version`, QR offline y checklist de terreno en `web/README.md`.
- **Multipantalla (`D88–D89`):** Paneles 1/2/3, pantalla secundaria y modo `--lan`.
- **Fase P7:** Vista Técnica RF (`PanelRF.svelte`), ingreso manual de clima, posición manual de PM/repetidores (`0003_clima_posiciones.sql`), cierre de incidente, exportación CSV (`SCI 211`, `SCI 204`, registro completo y despliegues) y reproducción histórica.

## [0.6.0] - 2026-12-02

### Added
- **Fase P6 (Mapa offline, `D85`, `D87`):** MapLibre GL + PMTiles (OpenStreetMap, relieve terrarium con curvas de nivel, capa satelital Sentinel-2 opcional), grilla UTM WGS-84 y rastros por `T_rastro`.
- **Fases P0–P5:** servidor FastAPI + SQLite (`aiosqlite`, WAL, `PRAGMA user_version`), motor de estados puro (`E1–E7`, `D42–D68`), API REST + SSE con `seq` monotónico, interfaz Svelte 5 + Tailwind v4 con tokens U2 y protocolo de nodo no identificado (`D77`).
