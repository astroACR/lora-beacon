# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-22 · B-0006 · HEAD con los cuatro commits de D127 sobre `ad2222f`
**Turno:** abierto por claude-code desde 2026-12-22 03:45 (hora de Chile); espera cierre de Diego. B-0005 (P9b) cerrada por Diego el 22-12. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. P9a, P9b y la limpieza de documentos (`D127`) terminadas.
**Bloqueos:** ninguno.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** P9c y P9d. La reescritura del historial (`D115`) quedó descartada (`D128`). `D126` (apagado térmico en la prioridad de estados) espera el paquete nuevo del protocolo (`D125`).
**Pruebas (21-12, copia Linux del working tree con P9b):** servidor 428 OK + 1 omitida con `TZ=America/Santiago` (4 fallan con `TZ=UTC`, C-025) · web `check` y `build` sin errores · Playwright 53/53 · APK nunca compilada.
**Pruebas (22-12):** `presentacion` `check` y `build` sin errores. Servidor y `web/` no se corrieron: solo cambió un comentario.
**Documentos:** los cambios de interfaz se registran en `docs/bitacora-ui.md` (antes `handoff-ui.md`).
**Cambios de uso:** con `--lan` el laptop también usa el token (lo carga solo); `--exportar-anonimo` y `--parear-anonimo` piden `--llave RUTA`; el `.xlsx` real del Cuerpo va en `data/`; `purgar` exige el servidor detenido.
**Pendiente futuro:** resto de la revisión de archivos obsoletos (sin aprobar); derivados CAD (C-072) cuando exista el modelo final del nodo. Los nombres de la maqueta se quedan como están.
**Próximo paso sugerido:** que Diego haga push y cierre el turno de B-0006; después, P9c.
