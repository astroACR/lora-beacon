# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-26 · B-0010 · HEAD con el commit de B-0010 sobre `5963327`; submódulo `firmware/` en `17b10d362`
**Turno:** abierto por claude-code desde 2026-12-26 19:03 (B-0010, arreglo del CI) — pendiente de cierre. B-0009 cerrado por Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. Formato 3 (`D125`, `D126`, `D129`) y latido por rol (`D123`) hechos sin nodos reales.
**Bloqueos:** no hay nodos reales: nada de banco ni P8b hasta que Diego avise.
**No tocar:** `firmware/` FW3 hasta que se implemente `D103`; `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida).
**Prioridad técnica:** que el CI del fork compile `2.7.26-lb.2` y pase `test_lorabeacon` tras el push; luego FW3 con `D103`. Con nodos: B-08, B-09, T5.3 y P8b. Compilar la APK queda para después (Diego).
**Pruebas (26-12, copia Linux):** servidor 436 OK + 1 omitida con `TZ=America/Santiago` · web `check` sin errores · Playwright 57/57 · `generar.py --verificar` OK (25 vectores) · firmware `test_lorabeacon` 9/9 en arnés local (no PlatformIO) · APK nunca compilada.
**Documentos:** los cambios de interfaz se registran en `docs/bitacora-ui.md`. El contrato SSE (`docs/api/sse-eventos.md`) lo vigila `test_c024_contrato_sse.py`. Los `.pb.h`/`.pb.cpp` del firmware se regeneran como dice `proto/README.md`.
**Cambios de uso:** el estado `termica` pasa a `apagado_termico`; ya no existe `U_term` ni las rutas demo `termica`/`enfriar` (ahora `apagado-termico`/`encender`). La base sube a la migración `0006` al arrancar.
**Pendiente futuro:** resto de la revisión de archivos obsoletos (sin aprobar); derivados CAD (C-072) cuando exista el modelo final del nodo.
**Próximo paso sugerido:** que Diego haga push de `lora-beacon`, revise que el CI quede en verde (también el del fork) y cierre el turno de B-0010.
