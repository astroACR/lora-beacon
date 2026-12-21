# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-21 · B-0005 · HEAD con los cuatro commits de P9b sobre `b728639`
**Turno:** abierto por claude-code desde 2026-12-21 14:19 (hora de Chile); espera cierre de Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. P9a y P9b terminadas.
**Bloqueos:** ninguno.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** reescritura del historial (`D115`, la hace Diego con respaldo previo); luego P9c y P9d. `D126` (apagado térmico en la prioridad de estados) espera el paquete nuevo del protocolo (`D125`).
**Pruebas (21-12, copia Linux del working tree con P9b):** servidor 428 OK + 1 omitida con `TZ=America/Santiago` (4 fallan con `TZ=UTC`, C-025) · web `check` y `build` sin errores · Playwright 53/53 · APK nunca compilada.
**Cambios de uso:** con `--lan` el laptop también usa el token (lo carga solo); `--exportar-anonimo` y `--parear-anonimo` piden `--llave RUTA`; el `.xlsx` real del Cuerpo va en `data/`; `purgar` exige el servidor detenido.
**Pendiente futuro:** revisar archivos basura del repo; decidir si los nombres de la maqueta pasan a ficticios.
**Próximo paso sugerido:** que Diego haga push, cierre el turno de B-0005 y reescriba el historial; después, P9c.
