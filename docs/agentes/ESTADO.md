# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-19 · B-0002 · HEAD `5dfd093` (+ cambios de B-0002 sin commit)
**Turno:** abierto por claude-code desde 2026-12-19 04:50 (hora de Chile); espera cierre de Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** fase P9 "Conciliación" (`D120`) escrita en `docs/plan-prototipo-ci.md`; ninguna subfase empezada.
**Bloqueos:**
- Revisión manual de 15 decisiones de mayday y seguridad (`D109`), pendiente de Diego. No bloquea P9a.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** P9a (C-001, C-005, C-006, C-007, C-056 y el banner de `D104`) antes de cualquier funcionalidad nueva; luego P9b, P9c y P9d en orden.
**Pruebas (según informe 17-12, no re-ejecutadas):** servidor 406 pruebas OK · proto 24/24 vectores · web `check` y `build` sin errores · APK nunca compilada.
**Pendiente futuro:** revisar archivos basura del repo (Diego ya borró `data/observaciones-fabian.md`).
**Próximo paso sugerido:** que Diego haga commit de B-0002 y cierre el turno; después, P9a.
