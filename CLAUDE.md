# CLAUDE.md: LoRa Beacon

Proyecto **Producto Primero** de sistema autónomo, sin internet, que le da al comandante del incidente (CI) la contabilidad automática del personal desplegado: quién está, desde cuándo, en qué estado y con qué tarea. Orientado a implementación operativa real en Cuerpos de Bomberos y comercialización (con empaquetado de tesis aplicada UNAB dic 2026–nov 2027 como capa posterior, sin bloquear ingeniería ni salidas con Comandancia, `D97`). Complementa el SCI y el PASS; no los reemplaza. El alcance prioriza **V1 operativa E2E (`RAK4631` + Servidor + APK Tablet + Carcasa real)**; V2 (barómetro estructural) y V3 (búsqueda RIT UWB / PCB propia Rev B) quedan para la etapa comercial v2.0 y de título. El autor, Diego Acuña, es bombero voluntario.

## Lee primero

1. **En Notion (fuente viva de gestión, vía Notion MCP):** [LoRa Beacon — Centro de Proyecto](https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3) (ERS Viva `LB-SRS`, Decisiones `D1–D93+`, Hitos y Tareas `T0.1–T7.1`, Pendientes GTO, Bitácora de Pruebas y Presupuesto/BOM) y la [Agent Operating Guide](https://app.notion.com/p/42c7541cea5981a79772cae5bea98a64).
2. `docs/contexto-proyecto.md`: estado actual, arquitectura, pendientes técnicos y lista de documentos del repo.
3. Software del servidor local y la interfaz del CI (`T1.2–T1.4`): `docs/plan-prototipo-ci.md` (stack D39, ajustes a la maqueta y fases P0–P8). El prompt de cada sesión está en `docs/prompt-prototipo-ci.md`.
4. Firmware de los nodos (`T1.1`, `T1.6` y parte de firmware de `T1.5`, `T5.4` y `G1`): `docs/plan-firmware.md` (fork como submódulo `firmware/`, compilación, configuración versionada, pruebas de banco B-01 a B-11 y fases FW0–FW7; D69–D73). El prompt del chat de firmware está en `docs/prompt-firmware.md`.

Según la tarea: `docs/handoff-ui.md` (interfaz del CI), `docs/handoff-pcb-revb.md` (PCB Rev B), `docs/handoff-firmware.md` (lo que el servidor espera del firmware), `docs/protocolo-nodo-no-identificado.md`, `proto/lorabeacon.proto` (formato de los mensajes propios, D62).

**Jerarquía.** La **ERS Viva en Notion** manda sobre los demás documentos. El repositorio contiene exclusivamente el código (`server/`, `web/`, `firmware/`), contratos (`proto/`), scripts, mapas, la app `presentacion/` y los handoffs/planes técnicos necesarios para programar. Toda decisión nueva aprobada, cambio de hito o resultado de prueba se registra en Notion (sin duplicar copias de gestión en el repo y sin subir secretos ni PII de voluntarios).

## Cómo trabajar

- Corrige las ideas incorrectas, cita fuentes y marca la confianza: verificado, inferencia o por verificar.
- No cambies decisiones ni alcance sin preguntar. Cada decisión nueva va como fila nueva en el Anexo F de la ERS; nunca se edita una decisión existente.
- Los requisitos no dependen de la plataforma: un hardware nuevo es una ficha nueva (Anexo A), no requisitos nuevos.
- Español chileno con "tú".

## Instrucciones para agentes de coding

- Trabaja por tarea del catálogo de hitos y respeta el orden de fases; no adelantes fases.
- Servidor local e interfaz: una fase de `docs/plan-prototipo-ci.md` por sesión. Al cerrarla, marca su casilla (sección 8) y anota desviaciones en la sección 10.
- Si algo es ambiguo o está en el Anexo H de la ERS o en la sección 9 del plan del prototipo, detente y pregunta en vez de asumir.
- Al terminar una tarea, verifica su criterio de aceptación y anota desviaciones o hallazgos.
- Stack (D39): `server/` con FastAPI + uvicorn + aiosqlite (sin ORM, migraciones SQL con `PRAGMA user_version`) + `meshtastic` + `utm`; `web/` con Svelte 5 + Vite + TypeScript + Tailwind v4 + MapLibre GL/PMTiles; SSE + REST. Sin nube ni CDN: nada se pide fuera de la red local, ni en operación ni en mantenimiento. Cualquier dependencia nueva se justifica.
- Clientes (D40): la laptop abre la interfaz en `http://localhost`; la tablet usa una APK de Capacitor (en `web/android/`) con la misma interfaz incluida, que encuentra el servidor por mDNS (`zeroconf`) con un QR de respaldo. Sin certificados ni dominio. La llave de firma de la APK nunca va al repositorio.
- El estado de los bomberos lo calcula el motor del servidor; la interfaz no lo deriva.
- La maqueta (`artifacts/`) se eliminó el 02-12-2026, tras aprobar el autor la paridad visual de P5; queda en el historial de git (`git show 056d5ff:artifacts/maqueta-ci-referencia.html`). La referencia visual es ahora la interfaz implementada en `web/`, con los tokens U2 en `web/src/lib/styles/tokens.css` y en `docs/handoff-ui.md`.
- Firmware basado en Meshtastic 2.7.26 (D21), región ANZ, preset **ShortSlow** (`SF8 / 250 kHz`, `D98` que actualiza `D19`; `ShortFast` y `MediumFast` comparativos en terreno), wearables en `CLIENT_MUTE` (`rebroadcast = NONE`) y solo repetidores `ROUTER` (`ALL` forzado al arrancar) + Gateway enrutan. Nunca uses el canal por defecto; en prototipo `tx_power` es permisivo hasta `22 dBm` del `SX1262`, con modo normativo `EIRP ≤ 27 dBm` SUBTEL configurable para comercialización (`D98`). Los mensajes propios van en el puerto 300 con `proto/lorabeacon.proto` (**Formato 2**, retrocompatible con Formato 1: `D60–D62`, `D91`, `D99`); ese archivo es el contrato entre firmware y servidor y no se cambia sin decisión nueva.
- Selector de 2 posiciones (D37): nodo e infraestructura; en infraestructura es gateway solo con conexión USB de datos al servidor local (GNSS y uso de canal leídos por USB local sin TX RF, más `Confirmacion` por bajada, `D76`/`D99`), si no es repetidor (`>= 2,0–2,5 m` de altura de antena, `D98`).
- Los datos de pruebas pueden contener datos personales de voluntarios: no los subas al repositorio. La BD, el token LAN (`token_pm.local`) y las exportaciones viven en `data/` (ignorada; ver `.gitignore`). La clave del canal va en `*.local.*` o en una variable de entorno, nunca versionada. Para análisis externo usa `--exportar-anonimo` (`VOL-001..N` + llave separada pareable contra el padrón `.xlsx`, `D101`).
- `modo_sombra` es configurable (`modo_sombra_defecto = true` en `config/parametros.toml`): se mantiene activo por defecto en las primeras salidas en Cuerpo y se apaga al pasar a producción (`D97`). Cuando está activo debe verse siempre en la interfaz (`SIS-SEG-01`).
