# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-21 · B-0004 · HEAD con los tres commits de P9a sobre `2edd873`
**Turno:** abierto por claude-code desde 2026-12-21 03:00 (hora de Chile); espera cierre de Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. P9a (confiabilidad del procesador) terminada; sigue P9b.
**Bloqueos:** ninguno.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** P9b, luego P9c y P9d. `D126` (apagado térmico en la prioridad de estados) espera el paquete nuevo del protocolo (`D125`): P9d o FW.
**Pruebas (21-12, copia Linux del working tree con P9a):** servidor 417 OK + 1 omitida con `TZ=America/Santiago` (4 fallan con `TZ=UTC`, C-025) · web `check` y `build` sin errores · Playwright 52/52 · APK nunca compilada.
**Pendiente futuro:** reescritura del historial (`D115`) después de P9b; revisar archivos basura del repo.
**Próximo paso sugerido:** que Diego haga push y cierre el turno de B-0004; después, P9b.
