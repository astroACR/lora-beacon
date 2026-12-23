# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-22 · B-0007 · HEAD con los cinco commits de P9c sobre `7ca48af`
**Turno:** abierto por claude-code desde el 22-12 (hora de Chile); espera cierre de Diego. B-0006 (limpieza de documentos) cerrada por Diego el 22-12. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. P9a, P9b, P9c y la limpieza de documentos (`D127`) terminadas.
**Bloqueos:** ninguno.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** P9d (configuración, simulador y documentos). `D126` (apagado térmico en la prioridad de estados) espera el paquete nuevo del protocolo (`D125`).
**Pruebas (22-12, copia Linux con P9c, `TZ=America/Santiago`):** servidor 429 OK + 1 omitida (4 fallan con `TZ=UTC`, C-025) · web `check` y `build` sin errores · Playwright 57/57, sin dejar archivos en `data/` · `cap sync android` OK con Node 24 · APK nunca compilada.
**Documentos:** los cambios de interfaz se registran en `docs/bitacora-ui.md`.
**Cambios de uso:** el CLI de Capacitor (`npx cap …`) pide Node ≥ 24. Playwright guarda su BD y mapas en la carpeta temporal del sistema (`lora-beacon-pw`). Con `--lan` el laptop también usa el token; `--exportar-anonimo` y `--parear-anonimo` piden `--llave RUTA`; el `.xlsx` real del Cuerpo va en `data/`; `purgar` exige el servidor detenido.
**Pendiente futuro:** probar `assembleRelease` en el PC de Diego; resto de la revisión de archivos obsoletos (sin aprobar); derivados CAD (C-072) cuando exista el modelo final del nodo.
**Próximo paso sugerido:** que Diego haga push y cierre el turno de B-0007; después, P9d.
