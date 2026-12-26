# Changelog

Todos los cambios relevantes de **LoRa Beacon** se documentan en este archivo.
El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y el versionado usa [SemVer](https://semver.org/lang/es/).
Las decisiones de diseño (`D1–D129+`) y el seguimiento de hitos viven en **Notion** (`LoRa Beacon — Centro de Proyecto`).

## [Unreleased]

### Formato 3: apagado térmico y latido por rol (26-12-2026, `D123`, `D125`, `D126`, `D129`)
Avance sin nodos reales; detalle en `docs/agentes/BITACORA.md` (B-0009).
- **Contrato (`proto/`):** Formato 3. `Latido.temp_dc` y `Termica` quedan reservados (la temperatura no viaja por radio) y se agrega `ApagadoTermico`. 25 vectores, dos de ellos con bytes de antes de `D125` para probar la compatibilidad.
- **Servidor:** estado `apagado_termico` en lugar de `termica` en la prioridad de estados (hasta el próximo paquete del nodo); se retira `U_term`; migración `0006` (tipo de evento nuevo); demo con "Apagado por calor" y "Vuelve a encender".
- **Web:** insignia "Apagado por calor" e ícono de rombo con "controlar por radio"; sin columna de temperatura en la Vista RF ni en la tarjeta.
- **Firmware (`firmware/`, `2.7.26-lb.2`):** modo del latido según el rol y gateway solo con su anuncio (`D123`); escalones térmicos locales de `D118` (potencia reducida, luego aviso y apagado), sin apagar con mayday activo (`D129`). Sin probar en banco.

### Conciliación P9 (17 al 23-12-2026, `D103–D128`)
Corrige los hallazgos del informe de reconciliación del 17-12. Detalle por fase en `docs/plan-prototipo-ci.md` (sección 10) y en `docs/agentes/BITACORA.md`.
- **P9a, confiabilidad (`D104`, `D111`, `D112`):** el procesador no se detiene ante errores de la base; banner "contabilidad detenida"; confirmación de cada copia de un mayday abierto, en cola si el gateway cae; aviso de mayday dañado.
- **P9b, datos personales y LAN (`D101`, `D106`, `D113`, `D115`–`D117`):** paquete anónimo sin texto libre y con la llave fuera; token del PM también en el laptop con `--lan`; `purgar` con el servidor detenido; padrón de ejemplo con nombres ficticios.
- **P9c, interfaz y APK (`D107`, `D119`):** marca de modo sombra en las cuatro exportaciones; contadores desde 800 px; errores claros al importar el `.xlsx`; Capacitor CLI 9; Playwright en carpeta temporal.
- **P9d, configuración y simulador (`D114`, `D122`, `D123`):** repetidor y gateway siempre en modo normativo de EIRP con límite único en `parametros.toml`; `T_mín` provisorio de 23 s para ShortSlow; simulador y gateway virtual en Formato 2 (batería en el latido, sin `T_tel`, bajada de `Confirmacion`); contrato SSE verificado por una prueba; pruebas independientes de la zona horaria y de git.
- Documentos retirados del repo y bitácora de la interfaz (`D127`); reescritura del historial descartada (`D128`).

### Added
- **Pivote nacional con plantilla `.xlsx` (`D92`, migración `0005`):**
  - Tablas `cuerpo`, `oficialidad` (plantilla base chilena editable) y `especialidades` (21 tablas totales en SQLite tras migraciones `0001`–`0005`), más `companias.codigo` (rangos opcionales de hasta 4 dígitos) y `voluntarios.clave_radial` / `compania_id` nullable. Instalaciones nuevas arrancan limpias.
  - Ingesta multi-pestaña `.xlsx` (`cuerpo_xlsx.py` con `openpyxl`): validación fila por fila con vista previa (*dry-run*), baja lógica (`activo = 0`), descarga de plantilla (`/api/cuerpo/plantilla.xlsx`), auto-sync de `config/*.xlsx` al arrancar, `ModalCuerpo.svelte` y ejemplos en `config/ejemplos/`.
- **Coexistencia híbrida con y sin wearable (`D93`):**
  - `asignacion.dispositivo_id` nullable y `cuadrilla.sin_nominar` (`+N` rápido en terreno); estado `sin_equipo` separado de la telemetría RF (`OK / en alerta / mayday`).
  - Endpoints `/api/personal/nominal`, `/api/personal/{id}/enlazar-equipo` y `/api/personal/{id}/retirar`, cuadrillas con `0 wearables` (`Sin tracking RF`), badge `×N` en mapa, contador `+N sin equipo` en `TopBar` y soporte completo en `SCI 204` y `SCI 211`.
- **Rediseño operativo CBP Peñaflor (`D90–D91`, migración `0004`):**
  - Apertura de incidente no bloqueante (actualiza `D32`), identidad en 3 capas (`node_id` por compañía → caracterización opcional por `numero_servicio` → cuadrilla opcional).
  - Tablas `companias` y `voluntarios` y padrón offline sintético (`config/padron_cbp.csv`).
  - `PanelPersonal.svelte` con vista dividida Compañías / Cuadrillas, filtros por especialidad y drag & drop inline.
  - Campo opcional volátil `uint32 numero_servicio = 7` en `Latido` (`proto/lorabeacon.proto`, Formato 1 retrocompatible) y vector `latido_con_numero_servicio` (21 vectores en `proto/vectores/formato1.json`).
- **Estandarización documental y gobernanza:**
  - `CHANGELOG.md`, `SECURITY.md` y CI en `.github/workflows/ci.yml`.
  - Arquitectura visual (`docs/arquitectura.md`), contrato API exportado (`docs/api/openapi.json`) y especificación SSE (`docs/api/sse-eventos.md`).
  - Documentación operativa de campo (`docs/operacion/`): Runbook de Puesto de Mando, guías rápidas para CI y Operador RF, política de privacidad y retención de datos (Ley 21.719), SOP de flasheo y checklist de cuartel.
  - Estándares de Firmware y Hardware: `docs/firmware-confiabilidad.md`, `docs/hardware-fmea.md`, plantillas de ensayo (`docs/plantillas/`) y estructura versionada `hardware/` con `hardware/rev-b/bom.csv`.

### Changed
- **Simulador `--demo` dinámico (`c746540`):** movimientos más dinámicos y fieles a un despliegue real en terreno.
- **Presentación Comandancia (`presentacion/`):** actualización de la Sección 5 (*El software*), respaldo `AdelantoCI.svelte` y notas del expositor al estado `D88–D93` y `P7` operativa.
- Conciliación de enlaces Repo ↔ Notion en 11 documentos (reemplazando referencias obsoletas y archivos migrados) y actualización de `docs/api/openapi.json` a 41 rutas (43 desde P9).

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
