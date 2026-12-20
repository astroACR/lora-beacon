# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-20 · B-0003 · HEAD `987a7f6` (+ commit de B-0003)
**Turno:** abierto por claude-code desde 2026-12-20 18:25 (hora de Chile); espera cierre de Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. Fase P9 "Conciliación" (`D120`) lista para empezar por P9a.
**Bloqueos:** ninguno. La revisión de mayday (`D109`) quedó cerrada con `D126`.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** P9a (C-001, C-005, C-006, C-007, C-056 y el banner de `D104`) antes de cualquier funcionalidad nueva; luego P9b, P9c y P9d. `D126` (apagado térmico en la prioridad de estados) se suma a P9.
**Pruebas (línea base 20-12, copia Linux de `987a7f6`):** servidor 405 OK + 1 omitida con `TZ=America/Santiago` (4 fallan con `TZ=UTC`, C-025) · proto 24/24 vectores · web `check` y `build` sin errores · Playwright 51/51 · APK nunca compilada.
**Pendiente futuro:** reescritura del historial (`D115`) después de P9b; revisar archivos basura del repo.
**Próximo paso sugerido:** que Diego cierre el turno de B-0003; después, P9a.
