# Estado del repo para agentes

Se reescribe entero al cerrar cada sesión (ver protocolo en `AGENTS.md`).

**Actualizado:** 2026-12-29 · B-0013 · HEAD con los commits de B-0013 sobre `245290c`; submódulo `firmware/` en `17b10d362`
**Turno:** abierto por claude-code desde 2026-12-29 02:41 (B-0013), trabajo terminado, pendiente de cierre por Diego. Antigravity sigue **pausado** hasta que Diego lo reanude (`D105`).
**En curso:** nada. Formato 3 (`D125`, `D126`, `D129`) y latido por rol (`D123`) hechos sin nodos reales; CI del fork y del repo en verde el 26-12.
**Bloqueos:** no hay nodos reales: nada de banco ni P8b hasta que Diego avise.
**No tocar:** `artifacts/` (de Diego); rama `rama-fabian-laptop` (excluida). `firmware/` FW3 solo en un turno propio.
**Prioridad técnica:** FW3 (mayday en el firmware); el encendido ya está definido (`D103`, `D130`). Con nodos: B-08, B-09, T5.3 y P8b. Compilar la APK queda para después (Diego).
**Pruebas:** 29-12 en el Windows de Diego: servidor 436 OK y 1 falla solo por CRLF (corregida), web `check` sin errores, Playwright 57/57. 26-12, copia Linux: servidor 436 OK + 1 omitida con `TZ=America/Santiago` · web `check` sin errores · Playwright 57/57 · `generar.py --verificar` OK (25 vectores) · firmware `test_lorabeacon` 9/9 en arnés local (no PlatformIO) · APK nunca compilada.
**Documentos:** los cambios de interfaz se registran en `docs/bitacora-ui.md`. El contrato SSE (`docs/api/sse-eventos.md`) lo vigila `test_c024_contrato_sse.py`. Los `.pb.h`/`.pb.cpp` del firmware se regeneran como dice `proto/README.md`.
**Cambios de uso:** el estado `termica` pasa a `apagado_termico`; ya no existe `U_term` ni las rutas demo `termica`/`enfriar` (ahora `apagado-termico`/`encender`). La base sube a la migración `0006` al arrancar.
**Pendiente futuro:** resto de la revisión de archivos obsoletos (sin aprobar); protección, fusible y venteo de la batería (revisión calificada); material final de la carcasa; compra de 10 nodos (`D132`); revisión a mano de P9.
**Próximo paso sugerido:** push de Diego y cierre de B-0013; luego FW3.
