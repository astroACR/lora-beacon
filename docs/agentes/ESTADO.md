# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-17 · B-0000 · HEAD `f8d7de6` (+ cambios de B-0001 sin commit)
**Turno:** cerrado por Diego 2026-12-17; Antigravity no retoma el trabajo anterior a la reconciliación. Antigravity está **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. Reconciliación repo ↔ Notion del 17-12 terminada; quedan respuestas pendientes de Diego (abajo).
**Bloqueos:**
- Revisión manual de 15 decisiones de mayday y seguridad (`D109`).
- 16 preguntas del grupo B de la clasificación del informe.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica al reanudar:** corregir C-001, C-005, C-006 y C-007 en el servidor (`D104`) antes de funcionalidad nueva.
**Pruebas (según informe 17-12, no re-ejecutadas):** servidor 406 pruebas OK · proto 24/24 vectores · web `check` y `build` sin errores · APK nunca compilada.
**Próximo paso sugerido:** que Diego haga commit de B-0001 y defina la primera tarea post-reconciliación.
