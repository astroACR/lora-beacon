---
name: analisis-integral
description: Ejecuta una auditoría integral de arquitectura e ingeniería sobre LoRa Beacon en todos sus ámbitos (Producto, Sistema, Proto, Servidor, UI/Tablet, Firmware, RF, Electrónica, CAD/DFM, Seguridad/Privacidad, Confiabilidad Mayday, Método de Tesis, DevOps y Riesgos) usando líneas base ejecutables, workflow paralelo F1->F2->F3 y verificación adversarial. Usar antes de hitos clave (G0, G1, G2, Rev B).
---

# Análisis Integral de Arquitectura e Ingeniería (`lora-beacon`)

Usa este procedimiento para repetir la auditoría transversal del proyecto en **solo lectura** antes de un hito (`G0`, `G1`, `G2`, `Rev B`) o tras cambios mayores en varios subsistemas.

## Reglas obligatorias

1. **Solo lectura sobre producto y Notion:** nunca modifiques código fuente, docs versionados ni bases en Notion durante F0–F5. La escritura en Notion (**F6**) solo ocurre si el usuario aprueba los hallazgos y borradores de decisiones (`DXX+`).
2. **Idioma y rigor:** español chileno con "tú" (`CLAUDE.md`). Cero métricas fabricadas (`STRICT_REAL_SOLVE`). Todo hallazgo debe incluir `confianza` (`verificado | inferencia | por_verificar`) y evidencia trazable (`archivo:línea`, comando real o fórmula citada).
3. **Privacidad:** nunca expongas PII de voluntarios (`config/padron_cbp.csv`, `config/ejemplos/*.xlsx` o `data/`). Reporta solo esquemas y conteos.
4. **Decisiones:** nunca edites decisiones existentes `D1–D110+`; toda recomendación que cambie alcance, arquitectura o parámetros va como **borrador `DXX+`**.

---

## Fases de Ejecución (`F0` → `F6`)

### F0 — Línea Base Ejecutable y Evidencia Común

Ejecuta y guarda las salidas en el directorio `scratch/f0/` de la conversación:

1. **Git y snapshot:** `git log --oneline -10` y `git status --short` (incluyendo estado del submódulo `firmware/`).
2. **Servidor + Contrato Proto:**
   - `cd server; uv run pytest -q` (en Windows bajo sandbox, `test_p8a_ingesta_virtual.py::test_corte_y_reconexion_del_gateway_sin_perder_eventos` puede requerir `BypassSandbox: true` por rebind de socket loopback).
   - `uv run --project server proto/vectores/generar.py --verificar` (24/24 vectores al 22-12-2026).
3. **Web + APK + Capturas "Ojos de Comandante":**
   - `cd web; npm run check; npm run build` y escaneo de `web/dist/` buscando URLs `https?://` externas.
   - `cd web; npx playwright test --reporter=list` (en Windows requiere `BypassSandbox: true` por tráfico loopback entre Playwright y Uvicorn).
   - Levanta `--demo` en puerto temporal y captura vistas críticas (`1280×800` claro/oscuro, modal cierre Mayday, `1024×768` tablet en `PanelPersonal`, `800×1280` retrato en Vista RF) verificando visualmente oclusiones de `MODO SOMBRA`, solapamiento de marcadores y truncamiento de texto.
4. **Firmware:** `cd firmware; pio run -e rak4631_lorabeacon` (en Windows requiere `BypassSandbox: true` si escribe en `~/.platformio`). Registra uso exacto de **Flash** y **RAM** y verifica pruebas nativas `test_lorabeacon`.
5. **CAD / DFM (si hay cambios en `hardware/`):** ejecuta `gemcad_check_step(checks=["dfm"], process="fdm")` sobre el ensamble `.step` y cada pieza impresa individual (ajustando `print_up` según orientación real, ej. `[1,0,0]` para `clip_trasero`) + `gemcad_query_model_db`.
6. **Cálculos RF y Trazabilidad:** corre el simulador Semtech AN1200.13 / Link Budget forestal (verificando `eirp_dbm = tx_power + ant_dbi - tx_cable_loss_db` y comparando modelos CSMA/CAD vs ALOHA) y el extractor automático de IDs `SIS-*`, `SW-*`, `PCB-*`, `FMEA-*`, `D*`, `H1/H3/H4`.
7. **Notion MCP (fuente maestra):** llama `notion-get-self`; si está autenticado, lee Centro de Proyecto, ERS Viva, Decisiones, Hitos, Presupuesto/BOM y Pendientes GTO (IDs en `.agents/skills/sincronizar-notion/SKILL.md`). Si devuelve error OAuth, continúa en modo offline marcando esas comprobaciones como `por_verificar`.

---

### F1 — Análisis Paralelo Multi-Ámbito (`run_workflow`)

Lanza en `parallel()` 7 agentes especialistas (`type_name="self"`, solo lectura) con salida JSON estricta `{ambito_resumen, semaforo, hallazgos: [{id, ambito, titulo, severidad, evidencia, confianza, impacto, recomendacion, requiere_decision}], metricas_clave}`:

1. **A7 (RF y Malla):** ocupación de canal vs `U_canal <= 25 %` y `H1 >= 95 %`, políticas de rol (`TRACKER` corte `40 %`, `ROUTER` `CORE_PORTNUMS_ONLY`), tráfico nativo competidor (`Position`, `DeviceMetrics`, `NodeInfo`), `EIRP <= 27 dBm` SUBTEL (cruce `D37` + `5,8 dBi`) y Link Budget + 1.ª Zona de Fresnel (`D29`).
2. **A3 + A6 (Proto y Firmware):** paridad `proto/` ↔ `lb_codec` ↔ `puerto_privado.py`, margen de Flash frente a fases pendientes `FW3–FW7` y rebase `D21`, sensores I2C (`SHTC3` vs `sd_temp_get()`), `SinglePortModule::wantPacket()` para `ROUTING_APP`, canal por nombre vs índice `0`, `TinyUSBDevice.mounted()` para `D37`, GNSS local GW (`D76`) y GPL-3.0.
3. **A2 + A4 (Sistema y Servidor):** C4 real vs `docs/arquitectura.md` y `docs/api/sse-eventos.md`, concurrencia `Procesador.refrescar()` (`asyncio.Lock`/snapshot), colisiones de estado (`temp_c` `D61` vs `TELEMETRY_APP`, `ts_tx=0`, `numero_servicio` `D93`), reconexión `SerialInterface` en Windows, cola `asyncio.Queue` y rendimiento SQLite `O(N)`.
4. **A5 (UI CI y Tablet):** visibilidad sin oclusión de `MODO SOMBRA` (`SIS-SEG-01`), objetivos táctiles `>= 44 px`, alternativa táctil a Drag & Drop en `PanelPersonal`, autoplay Web Audio (`D45`/`D89`), sincronía `web/android` vs `web/dist`, plugin mDNS API 34 y code-splitting.
5. **A8 + A9 (Electrónica, Energía y CAD):** power budget real por modo (`>= 12 h` wearable / `>= 4 h` repetidor), duty-cycle `L76K` y `SX1262`, pinout WisBlock, `BOM` Rev A/B (`FMEA-01`, `DWM3001C`, `J_SENS`), DFM OpenCASCADE (espesores `>= 1,2 mm`, holguras IPEX, largo tornillos vs LiPo, compresión/relleno O-ring, térmica HDT).
6. **A10 + A11 (Seguridad y Mayday):** modelo STRIDE sobre `--lan` (`X-Perfil`, CORS, DoS SSE/XLSX, CSV injection), `CryptoEngine` AES-CTR y `LbGatewayTracker`, Ley 21.719 (retención/purga/cifrado en reposo), historial Git sin secretos/PII, y Árbol de Fallas (FTA) E2E del Mayday frente a `< 10 s` (`G1`).
7. **A1 + A12 + A13 + A14 (Producto, Tesis, DevOps, Riesgos):** depuración de matriz `SOLO_DOC`/`CODIGO_SIN_TEST`, validez experimental de `H1` (`6+4`), `H3` (`A/B`), `H4` y `SUS`, brechas en `.github/workflows/ci.yml` y `uv.lock`, y cuellos de botella en ruta crítica.

---

### F2 — Cruce Inter-Ámbitos

Un agente integrador consume los JSON de F1 y busca contradicciones entre fronteras (`RF ↔ Energía ↔ H1`, `FW ↔ Proto ↔ Servidor ↔ UI`, `Electrónica ↔ CAD ↔ Operación`, `Seguridad LAN ↔ UX sin login`) más una tabla **As-Built vs. As-Documented**.

### F3 — Verificación Adversarial

Un agente independiente revisa **cada** hallazgo `critica` o `alta` de F1 y F2 intentando refutarlo contra el código fuente, logs F0 y fórmulas físicas, emitiendo veredicto `CONFIRMADO`, `AJUSTADO` o `REFUTADO` con justificación exacta.

### F4 — Síntesis Ejecutiva

Genera un artefacto integral con:
1. Semáforo A1–A14 y métricas F0.
2. Tabla maestra post-F3.
3. Cruces F2 y divergencias As-Built vs. Docs.
4. Tablas cuantitativas RF/H1, Flash FW, Power Budget y DFM CAD (con vistas/capturas copiadas al directorio de artefactos).
5. FTA Mayday + STRIDE/Ley 21.719.
6. Pre-mortem del próximo hito (`G1`/`G2`) + trazabilidad + validez estadística.
7. Backlog por hito y **borradores `DXX+`** comparados.

### F5–F6 — Revisión del Autor y Conciliación en Notion (Opcional)

Presenta al usuario el informe y los borradores `DXX+`. Solo tras su aprobación explícita (y con Notion MCP autenticado), ejecuta `sincronizar-notion` para actualizar el Panel de Sincronización, Pendientes o nuevas filas en Anexo F.
