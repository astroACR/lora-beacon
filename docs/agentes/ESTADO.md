# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-23 · B-0008 · HEAD con los commits de P9d sobre `7438c61`
**Turno:** abierto por claude-code desde el 23-12 (hora de Chile); espera cierre de Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. La fase P9 (conciliación, P9a–P9d) está terminada.
**Bloqueos:** ninguno.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** firmware (FW3 con `D103`; `D123` y `D126` en FW5) y P8b con nodos reales. Compilar la APK queda para después (Diego).
**Pruebas (23-12, copia Linux con P9d):** servidor 435 OK + 1 omitida con `TZ=America/Santiago`; también pasan con `TZ=UTC` y fuera de git (C-025) · web `check` sin errores · Playwright 57/57, sin dejar archivos en `data/` · APK nunca compilada.
**Documentos:** los cambios de interfaz se registran en `docs/bitacora-ui.md`. El contrato SSE (`docs/api/sse-eventos.md`) lo vigila `test_c024_contrato_sse.py`: si cambia un campo, hay que actualizarlo.
**Cambios de uso:** `configurar_nodo.py` rechaza `--permisivo-eirp` en repetidor y gateway y avisa en el wearable si pasa de 27 dBm; el límite de EIRP está solo en `parametros.toml`. `T_mín` provisorio de 23 s. Ya no existe `T_tel`. El CLI de Capacitor pide Node ≥ 24.
**Pendiente futuro:** resto de la revisión de archivos obsoletos (sin aprobar); derivados CAD (C-072) cuando exista el modelo final del nodo.
**Próximo paso sugerido:** que Diego haga push y cierre el turno de B-0008.
