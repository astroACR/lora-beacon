# Bitácora de agentes

Libro de novedades entre sesiones de Antigravity, Claude Code y los cambios manuales de Diego. **Solo se agregan entradas al final; nunca se edita ni se borra una anterior.** Protocolo en `AGENTS.md`. Si el archivo pasa de ~1.000 líneas, Diego lo archiva por mes (`BITACORA-AAAA-MM.md`).

## Plantilla (máximo ~20 líneas por entrada)

```markdown
## B-0000 · AAAA-MM-DD · agente (modelo) | Diego (manual)
**Tarea:** T#.# · fase P#/FW# · **D##:** … · **Commits:** hash, hash
**Objetivo:** una línea.
**Hecho:**
- archivo o carpeta: qué cambió y por qué, en una línea.
**Verificación:** comando → resultado (verificado | inferencia | por verificar)
**Desviaciones:** ninguna | qué se adelantó o se apartó del plan y por qué.
**Pendiente / siguiente paso:** …
**Preguntas para Diego:** …
**Contexto fuera del repo:** resumen del plan o walkthrough del agente, si existió.
**Turno:** cerrado por Diego | abierto — pendiente de cierre
```

---

## B-0000 · 2026-12-17 · línea base (reconciliación, Claude)
**Tarea:** reconciliación integral repo ↔ Notion · **D##:** D103–D109 · **Commits:** hasta `f8d7de6` (último de `main`)
**Objetivo:** punto de partida común para que ningún agente tenga que re-analizar el repo entero.
**Hecho (resumen del informe del 17-12, guardado fuera del repo por Diego):**
- Hasta el 17-12 casi todos los cambios los hizo Antigravity; 75 conflictos detectados (4 críticos). Notion se puso al día con D1–D102 y se registraron D103–D109.
- Estado real: servidor maduro pero con C-001 (procesador muere en silencio ante error SQLite); interfaz web OK, APK nunca compilada; firmware solo FW0–FW2 (mayday no existe); protocolo Formato 2 consistente; hardware Rev A solo CAD; `docs/` atrasado (flasheo y handoff de firmware siguen en MediumFast/TRACKER/Formato 1).
- `docs/especificacion-requerimientos.md` se borró en `9b1c824` (04-12); su texto está en `git show 9b1c824^:docs/especificacion-requerimientos.md`.
- Ramas locales sobrantes (`swarm-p5b-8dc7952c`, `subagent-Phase-P7-…`) ya están fusionadas en `main`; limpieza pendiente de Diego.
**Verificación:** según el informe (verificado allí); no re-ejecutado en esta entrada.
**Pendiente / siguiente paso:** ver `ESTADO.md`.
**Turno:** cerrado por Diego

## B-0001 · 2026-12-17 · claude-code (Opus 5.5)
**Tarea:** método de trabajo compartido entre agentes · **D##:** D105, D110 · **Commits:** ninguno (Diego hace commit)
**Objetivo:** cumplir D105 y dejar un protocolo común de contexto entre Antigravity y Claude Code.
**Hecho:**
- `AGENTS.md` (nuevo): reglas comunes, protocolo de sesión con cierre de turno por Diego, formato de commit y glosario. Trae lo vigente de `CLAUDE.md` más D103–D108.
- `CLAUDE.md`: reducido a `@AGENTS.md` más lo exclusivo de Claude Code.
- `docs/agentes/BITACORA.md` y `docs/agentes/ESTADO.md` (nuevos).
- `.gitignore`: se quita `.agents/skills/` para versionar las skills (D105). Revisadas: sin datos personales.
- `.agents/skills/analisis-integral/SKILL.md`: `D1–D96+` → `D1–D110+`.
**Verificación:** revisión de texto; sin código tocado.
**Desviaciones:** ninguna.
**Pendiente / siguiente paso:** Diego revisa, hace commit (sugerido: `docs(agentes): método de trabajo compartido` con `D105, D110 · B-0001`) y push.
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego al aprobar esta entrega

## B-0002 · 2026-12-19 · claude-code (Opus 5.5)
**Tarea:** fase P9 "Conciliación" en el plan del prototipo · **D##:** D111–D124 (D120 abre P9) · **Commits:** ninguno (Diego hace commit)
**Objetivo:** dejar en `docs/plan-prototipo-ci.md` las correcciones del informe del 17-12 y de D103–D124, ordenadas en subfases con criterio de aceptación.
**Hecho:**
- Sección 8: línea [x] para D90–D102 (implementadas sin fase) y subfases P9a (confiabilidad del procesador, prioridad 0), P9b (datos personales y acceso LAN), P9c (interfaz y APK) y P9d (configuración, simulador y documentos).
- Sección 10: subsección "P9. Conciliación" con la desviación de orden y la lista de tareas de firmware y hardware que no van en P9 (van a `plan-firmware.md` y a la ficha Rev A).
- Cambio manual registrado: Diego borró `data/observaciones-fabian.md` (archivo basura, confirmado por Diego el 19-12). La revisión de otros archivos basura del repo queda para una fase futura de la conciliación.
**Verificación:** `git diff --ignore-cr-at-eol --stat`: el plan solo suma líneas (69), sin borrar nada; CRLF conservado. Sin código tocado.
**Desviaciones:** ninguna.
**Pendiente / siguiente paso:** Diego hace commit (sugerido: `docs(plan): fase P9 conciliación` con `D120 · P9 · B-0002`) y push; luego P9a.
**Preguntas para Diego:** revisión manual de las 15 decisiones de mayday (D109), fuera del repo.
**Turno:** Cerrado por Diego.

## B-0003 · 2026-12-20 · claude-code (Opus 5.5)
**Tarea:** cierre de la revisión de mayday, pruebas de base antes de P9a y reorden de Hitos · **D##:** D109, D126, D97, D120 · **Commits:** el de esta entrada
**Objetivo:** dejar todo listo para empezar P9a (confiabilidad del procesador) con una línea base medida.
**Hecho:**
- Revisión de las 15 decisiones de mayday (D109): 13 siguen vigentes; D43 (prioridad de estados) y D66 (contador "en alerta") se enmiendan con D126: "apagado térmico" ocupa el lugar de "térmica" (D118, D125). Registrada en Notion.
- Notion, Hitos y Tareas: etapas reordenadas según D97 (Producto Primero): 1. Producto V1 (33 filas, incluye P0–P9 y FW0–FW7), 2. Implementación con Comandancia (T2.2, T6.1), 3. Proyecto de título en paralelo (T0.1–T0.3, T0.6, T6.2, T7.1), 4. Roadmap v2.0 (T3.x, T4.x, T5.1, T5.3, T5.3b).
- Pruebas de base sobre `987a7f6` (copia en Linux, Python 3.12, Node 22; no en Windows):
  - Servidor con `TZ=America/Santiago`: 405 passed, 1 skipped (submódulo `firmware/` no incluido en la copia).
  - Servidor con `TZ=UTC`: 4 fallan por la zona horaria (C-025, ya en P9d).
  - Proto: `generar.py --verificar` OK, 24 vectores (el archivo se llama `formato1.json` pero declara formato 2).
  - Web: `check` 0 errores y 0 avisos; `build` OK; Playwright 51/51.
**Verificación:** salidas de las corridas de arriba. Sin código tocado.
**Desviaciones:** las pruebas no se corrieron en el Windows de Diego (la VM no tiene red para instalar dependencias).
**Pendiente / siguiente paso:** P9a. La reescritura del historial (D115) va después de P9b.
**Preguntas para Diego:** ninguna.
**Turno:** Cerrado por Diego

## B-0004 · 2026-12-21 · claude-code (Opus 5.5)
**Tarea:** P9a, confiabilidad del procesador · **D##:** D100, D104, D111, D112, D120 · **Commits:** los tres de esta entrada (server, web, docs)
**Objetivo:** que ningún error de base de datos ni paquete dañado detenga la contabilidad sin que el PM lo vea.
**Hecho:**
- C-001 y D104: el procesador captura errores por lote, reintenta evento por evento (hasta 30 veces; datos inválidos se descartan de inmediato) y sigue con los demás. Un supervisor reinicia el bucle si cae. `/api/salud` y el pulso SSE traen `procesador` (activo, pendientes, errores, reinicios, descartados) y `paquetes_descartados`.
- D104 en la web: banner fijo "CONTABILIDAD DETENIDA" sin sonido cuando el procesador no avanza; línea de salud del servidor en el panel RF.
- C-007: la foto se lee en una sola transacción de lectura (`BaseDatos.leer()`); `componer()` tolera asignaciones de un bombero que ya no está.
- C-005 y D111: `Confirmacion` ante cada copia de un mayday abierto (no ante latidos ni alarmas cerradas); si el gateway no está, queda en cola y sale al reconectar.
- C-006 y D112: un mayday dañado o con id 0 llega como aviso en la barra ("Mayday dañado de <bombero>") sin alarma; el operador lo descarta y queda en la bitácora. Ruta nueva `POST /api/maydays-danados/{node_id}/descartar`.
- C-056: el lote ya no se reordena; se respeta el orden de llegada.
- `docs/api/openapi.json` regenerado y `docs/api/sse-eventos.md` actualizado.
**Verificación:** copia Linux del working tree, `TZ=America/Santiago`: servidor 417 passed, 1 skipped (12 pruebas nuevas en `test_p9a_confiabilidad.py`); web `check` sin errores, `build` OK, Playwright 52/52 (nueva `p9a.spec.ts`: bloquea la base 8 s y ve aparecer y desaparecer el banner). Prueba manual contra la demo con la base bloqueada: sin eventos perdidos.
**Desviaciones:** D126 (apagado térmico en la prioridad de estados) no entra en P9a: necesita el paquete nuevo del protocolo (D125); queda para P9d o FW. Los maydays dañados viven solo en memoria (se pierden al reiniciar el servidor). Pruebas no corridas en el Windows de Diego.
**Pendiente / siguiente paso:** P9b. Reescritura del historial (D115) después de P9b.
**Preguntas para Diego:** ninguna.
**Turno:** Cerrado.

## B-0005 · 2026-12-21 · claude-code (Opus 5.5)
**Tarea:** P9b, datos personales y acceso LAN · **D##:** D101, D106, D113, D115, D116, D117, D120 · **Commits:** los cuatro de esta entrada (server, web, padrón de ejemplo, docs)
**Objetivo:** que ningún dato personal salga del equipo del Cuerpo por el paquete anónimo, los logs o la red, y que el token del PM proteja también al laptop con `--lan`.
**Hecho:**
- C-004 y D106: el paquete anónimo no lleva texto libre; de la bitácora solo pasan ids (bombero como `VOL-xxx`) y códigos fijos. `--exportar-anonimo` y `--parear-anonimo` exigen `--llave` fuera del paquete; el reporte nominal queda junto a la llave.
- C-014 y D116: `purgar` borra también eventos y alarmas cerradas sin incidente anteriores al corte. El servidor toma `<bd>.servidor.lock` mientras corre y `purgar` se niega si está tomado.
- C-019 y D117: el `.xlsx` real del Cuerpo se sincroniza al arrancar desde `data/`, ya no desde `config/`.
- C-016 y D113: con `--lan` toda `/api/*` (salvo `GET /api/version`) y `/mapas/*` piden el token, también desde el laptop. `/api/version` lo entrega solo a clientes locales con origen permitido. CORS: localhost, `capacitor://localhost` y el `.local` propio.
- C-015: filtro que oculta `token_pm=` en el log de acceso de uvicorn (verificado con el servidor real).
- C-017 y C-051: `token_pm.local` con permisos `0600`; `*.local` y `*.servidor.lock` en `.gitignore` y en el control de secretos del CI. Rotar el token queda en la bitácora y corta los SSE abiertos con el token anterior.
- C-021: importar el padrón por la API queda en la bitácora con perfil y conteo. C-022: la consola registra `bombero:<id>`, no nombres.
- Web: mapas, plantilla `.xlsx`, importación del Cuerpo y barra del simulador envían el token.
- D115: padrón de ejemplo con "Voluntario 01…24" en `config/padron_cbp.csv`, `config/ejemplos/cbp_penaflor.xlsx`, `cuerpo_xlsx.py`, pruebas y un placeholder de la web.
**Verificación:** copia Linux del working tree, `TZ=America/Santiago`: servidor 428 passed, 1 skipped (11 pruebas nuevas en `test_p9b_privacidad_lan.py`); web `check` sin errores, `build` OK, Playwright 52/52 más `lan.spec.ts` nueva (laptop con `--lan`). Servidor real con `--lan`: el log de acceso muestra `token_pm=***`.
**Desviaciones:** los nombres del escenario de la maqueta (`escenario_maqueta.py` y sus pruebas: "P. Rojas", "J. Soto"…) no se cambiaron; algunos apellidos coinciden con los del padrón de ejemplo, así que un `git grep` por apellido todavía los encuentra. La reescritura del historial (D115) sigue pendiente y la hace Diego. Pruebas no corridas en el Windows de Diego.
**Pendiente / siguiente paso:** reescritura del historial (D115, Diego, con respaldo previo); luego P9c.
**Preguntas para Diego:** ¿cambiamos también los nombres de la maqueta a ficticios? R: No hay nombres reales en la maqueta.
**Turno:** Cerrado

## B-0006 · 2026-12-22 · claude-code (Opus 5.6)
**Tarea:** limpieza de documentos obsoletos y presentación al día · **D##:** D127, D128 · **Commits:** `106b873`, `8f0f2be`, `3fa906f` y el de esta entrada
**Objetivo:** sacar del repo los documentos vencidos sin perder su contexto y dejar `presentacion/` según el estado actual del proyecto.
**Hecho:**
- Diego cerró el turno de B-0005 (P9b) por escrito el 22-12 y dio el turno a esta sesión.
- Borrados, pedidos por Diego por escrito (21-12): `docs/contexto-proyecto.md`, `docs/prompt-prototipo-ci.md` y `docs/prompt-firmware.md`. Lo que no estaba en el repo quedó antes en Notion, página "Contexto rescatado de documentos retirados del repo".
- `docs/plan-firmware.md`: sección 12 nueva con los pendientes A–E que solo estaban en `prompt-firmware.md`.
- `docs/handoff-ui.md` pasa a `docs/bitacora-ui.md`: registro de todos los cambios de la interfaz, con plantilla. Desde ahora, cada cambio visible en `web/` lleva una entrada ahí.
- `presentacion/`: ShortSlow, wearables que no retransmiten, apagado térmico (marcado como diseñado, aún no implementado), batería Li-ion, roadmap v2.0. Cierra C-062.
- Referencias corregidas en `AGENTS.md`, `README.md`, `docs/plan-prototipo-ci.md` y un comentario de `FirefighterRow.svelte`.
**Verificación:** copia Linux: `presentacion` con `check` (105 archivos, 0 errores, 0 avisos) y `build` OK; láminas revisadas en Chrome. `git grep` sin referencias vivas a los archivos retirados. No se corrieron las pruebas del servidor ni de `web/`: ahí solo cambió un comentario.
**Desviaciones:** la línea 446 del plan del prototipo sigue nombrando los archivos retirados porque es registro histórico. D128 descarta la reescritura del historial que pedía D115; el plan (P9b) y B-0005 todavía la mencionan como pendiente.
**Pendiente / siguiente paso:** P9c (interfaz y APK). Derivados CAD (C-072) hasta tener el modelo final del nodo. El resto de la revisión de archivos obsoletos sigue sin aprobación.
**Preguntas para Diego:** ninguna.
**Turno:** Cerrado.

## B-0007 · 2026-12-22 · claude-code (Opus 5.5)
**Tarea:** P9c, interfaz y APK · **D##:** D107, D119, D120 · **Commits:** los cinco de esta entrada (server, web, Capacitor, pruebas, docs)
**Objetivo:** cerrar los hallazgos de interfaz y APK de la conciliación: marca de modo sombra en todas las exportaciones, contadores en la tablet, importación del `.xlsx` robusta y pruebas que no ensucian `data/`.
**Hecho:**
- Diego cerró el turno de B-0006 el 22-12 y dio el turno a esta sesión.
- C-012 y D107: SCI 204, registro CSV y despliegues CSV llevan "Modo sombra: Sí/No" en la fila del incidente, como SCI 211.
- C-043 y D119: los contadores (OK, alerta, mayday, sin equipo) se ven desde 800 px, compactos (ícono y número) bajo 1280 px. Bajo 800 px siguen ocultos: no caben sin recortar el aviso de modo sombra.
- C-040: importar el `.xlsx` del Cuerpo pasa por `enviarXlsx` en `cliente.ts`: revisa la respuesta y muestra el mensaje del servidor (por ejemplo, el token vencido).
- C-023: al llegar al tope de conexiones SSE sale la secundaria más antigua; una principal solo si no queda ninguna secundaria.
- C-041: `@capacitor/cli` 9.2 (arregla la alerta de `tar`); `npx cap sync android` sin errores. Agrega `network_security_config.xml` (HTTP en la LAN).
- C-058: la reproducción del cierre muestra "sin dato" (trazo gris) para un bombero sin estado, en vez de OK.
- C-059: Playwright escribe BD y mapas en la carpeta temporal del sistema; `sembrar_equipos.py` acepta esa carpeta.
- C-042: `p9c.spec.ts` con cuatro pruebas (contadores a 800×1280, mayday en las dos pantallas, `.xlsx` desde un cliente no local con y sin token, incidente con modo sombra apagado y sus cuatro CSV).
**Verificación:** copia Linux, `TZ=America/Santiago`: servidor 429 passed, 1 skipped (prueba nueva de C-023 y aserción de D107 en las cuatro exportaciones); web `check` sin errores, `build` OK, Playwright 57/57; `data/` queda solo con `README.md` tras la suite.
**Desviaciones:** el CLI de Capacitor 9 pide Node 24; el CI usa Node 22, pero no corre el CLI. `npm audit` sigue con 5 altas por `plist` (solo iOS, solo desarrollo). Gradle y `assembleRelease` no se probaron (sin SDK de Android). Pruebas no corridas en el Windows de Diego.
**Pendiente / siguiente paso:** Diego prueba `npx cap sync android` y `assembleRelease` con Node ≥ 24. Luego P9d.
**Preguntas para Diego:** ninguna.
**Turno:** Cerrada, por diego.

## B-0008 · 2026-12-23 · claude-code (Opus 5.5)
**Tarea:** P9d, configuración, simulador y documentos · **D##:** D98–D101, D106, D114, D122, D123 · **Commits:** los de esta entrada (configuración, simulador, pruebas, docs)
**Objetivo:** cerrar la fase P9: configuración de radio según D114 y D122, simulador en Formato 2 y documentos al día con el código.
**Hecho:**
- C-028 y D114: `configurar_nodo.py` deja repetidor y gateway siempre en modo normativo (con `--permisivo-eirp` da error) y avisa cuando el permisivo pasa de 27 dBm. El límite sale solo de `parametros.toml [radio].eirp_max_dbm`.
- C-026 y D122: `T_mín` = 23 s, provisorio, en `parametros.toml` y `wearable.toml` (prueba que los compara). Canal con ShortSlow: 3,2 % con 1 salto y 9,5 % con 3.
- C-027 y D123: sin `T_tel`. El simulador y el gateway virtual mandan la batería en el latido, solo el gateway entrega métricas (por USB, cada 15 s) y ambos reciben la `Confirmacion` del mayday.
- C-024: `docs/api/sse-eventos.md` reescrito desde el código, con `test_c024_contrato_sse.py`.
- C-025: las pruebas fijan la zona de Chile y omiten la de git fuera de un repo.
- C-011 y C-020: SOP de flasheo, `handoff-firmware.md`, `firmware-confiabilidad.md`, `plan-firmware.md`, `config/README.md`, `proto/README.md`, `SECURITY.md`, `privacidad-y-datos.md` y ayuda de `--lan`.
- C-052, C-067 y C-045: conteos (24 vectores, 43 rutas), `CHANGELOG` con P9, `README` con D1–D128+ y el plan sin referencias a la ERS borrada.
- ERS Viva en Notion: Tabla 4.1 (`T_mín`, `T_tel` retirado, modo normativo) y Anexo C recalculado.
- Playwright: dos pruebas del mapa (`redisenio-cbp`, `p7`) chocaban con marcadores superpuestos al cambiar la escena simulada; ahora pasan sin depender de eso.
**Verificación:** copia Linux: servidor 435 passed, 1 skipped con `TZ=America/Santiago`; 428 passed, 2 skipped con `TZ=UTC` fuera de git (antes de las pruebas de C-024). Web `check` sin errores, Playwright 57/57, `data/` limpia.
**Desviaciones:** D123 se aplicó como "el gateway no emite latido periódico": el anuncio al abrir el incidente sigue (D99, SW-INT-04). D123 y D126 en el firmware quedan para FW. `generar.py --verificar` no se corrió (falta `grpc_tools` en la copia). Pruebas no corridas en el Windows de Diego.
**Pendiente / siguiente paso:** P9 completa. Compilar la APK (Diego, más adelante). Siguen FW (D103, D123, D126) y P8b con nodos reales.
**Preguntas para Diego:** ninguna.
**Turno:** Cerrado, por diego.

## B-0009 · 2026-12-26 · claude-code (Opus 5.5)
**Tarea:** firmware sin nodos reales: Formato 3, latido por rol y apagado térmico · **D##:** D118, D123, D125, D126, D129 · **Commits:** los de esta entrada en `lora-beacon` y `17b10d362` en `firmware/` (`lb/2.7.26`)
**Objetivo:** avanzar lo que no necesita nodos: la temperatura fuera de la radio, el aviso de apagado por calor de punta a punta y el modo del latido según el rol.
**Hecho:**
- Contrato Formato 3 (`D125`): `temp_dc` y `Termica` reservados, `ApagadoTermico` nuevo (campo 9, sin campos). `generar.py` regenera 25 vectores, con dos `legado_*` de bytes fijos que prueban que los paquetes de antes se aceptan e ignoran la temperatura. `--verificar` corrido.
- Servidor (`D126`): estado `apagado_termico` en lugar de `termica`, vigente desde el aviso hasta el próximo paquete del nodo; se retira `U_term` (motor, parámetros, API); migración `0006` reconstruye `evento` para aceptar el tipo nuevo; simulador y demo con `apagado-termico` y `encender`; gateway virtual sin temperatura.
- Web: "Apagado por calor" en insignia, ícono y mapa; sin temperatura en la Vista RF ni en la tarjeta (ver `docs/bitacora-ui.md`).
- Firmware (`2.7.26-lb.2`): `.pb.h`/`.pb.cpp` regenerados con nanopb 0.4.9.1; latido sin temperatura y con el modo del rol (`D123`), gateway solo con su anuncio al arrancar; escalones térmicos de `D118` cada 5 s (55 °C por 30 s baja a 17 dBm; 62 °C por 15 s avisa y apaga a los 5 s); sin apagado con mayday activo (`D129`, decidida hoy por Diego y registrada en Notion).
**Verificación:** copia Linux: servidor 436 passed, 1 skipped (`TZ=America/Santiago`); web `check` sin errores; Playwright 57/57. Firmware: PlatformIO no se pudo instalar (red bloqueada), así que `test_lorabeacon` se compiló con un arnés local (g++ con ASan/UBSan, nanopb 0.4.9.1 y Unity; RTC simulado): 9 de 9. `LoraBeaconModule.cpp` no se compiló: lo compila el CI del fork después del push.
**Desviaciones:** umbrales térmicos provisorios hasta T5.3. El tope de potencia del escalón 1 se aplica solo en RAM. Sin motor háptico todavía: el patrón de vibración del escalón 2 queda para cuando exista (DRV2605L). Con `D123` el tracker del gateway ya no recibe latidos periódicos: un anuncio nuevo con clave pública reemplaza al gateway pasados 195 s (por probar en banco). Pruebas no corridas en el Windows de Diego.
**Pendiente / siguiente paso:** Diego hace push del fork (`firmware/`, rama `lb/2.7.26`) y luego de `lora-beacon`, y revisa que el CI del fork compile y pase `test_lorabeacon`. Con nodos: B-08, B-09 y el ensayo térmico T5.3.
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego 2026-12-26 19:03

## B-0010 · 2026-12-26 · claude-code (Opus 5.6)
**Tarea:** corregir la falla del CI en "Higiene documental y secretos" · **D##:** sin D## · **Commits:** el de esta entrada
**Objetivo:** que el control de referencias a documentos migrados no falle por el registro histórico.
**Hecho:**
- Diego cerró el turno de B-0009 el 26-12 y dio el turno a esta sesión.
- `.github/workflows/ci.yml`: el `grep` de documentos migrados excluye `BITACORA*.md`. Fallaba por la nota histórica de B-0000, que no se puede editar; no había enlaces rotos.
**Verificación:** mismo comando del CI sobre los archivos del repo: sin coincidencias; con una referencia vieja puesta en `ESTADO.md` (en una copia) la sigue detectando. El control de secretos también pasa (verificado). La corrida en GitHub queda para después del push (por verificar).
**Desviaciones:** ninguna.
**Pendiente / siguiente paso:** push de Diego y revisar que el CI quede en verde. Sigue pendiente revisar el CI del fork del firmware (B-0009).
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego 2026-12-26 19:11, con el CI de `90c8ba3` en verde

## B-0011 · 2026-12-27 · claude-code (Opus 5.6)
**Tarea:** dejar los modelos 3D de fabricantes fuera de Git · **D##:** sin D## · **Commits:** el de esta entrada
**Objetivo:** que `hardware/rev-a/modelos/` quede solo en el PC de Diego.
**Hecho:**
- `.gitignore`: se agrega `hardware/rev-a/modelos/`, pedido por Diego el 27-12. Nunca estuvo versionada; los archivos no se tocan.
**Verificación:** `git check-ignore` reconoce la carpeta y `git status` ya no la muestra (verificado). Sin pruebas: no cambia código.
**Desviaciones:** ninguna.
**Pendiente / siguiente paso:** push de Diego.
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego 2026-12-27 17:04

## B-0012 · 2026-12-27 · claude-code (Opus 5.6)
**Tarea:** limpiar `hardware/rev-a/` y dejar solo los STL vigentes · **D##:** sin D## · **Commits:** el de esta entrada
**Objetivo:** que el repo tenga la carcasa actual y no la v4.
**Hecho:**
- Diego lo pidió por escrito el 27-12 ("limpieza por completo de la carpeta rev-a, dejar solamente los stls actuales"), en la misma sesión de B-0011.
- Borrados: `cad/` completa (v4), `BOM_LoRa_Beacon_RevA.xlsx` y `especificacion-d1.md`. Se recuperan desde `40c4f58`. También un respaldo `.FCBak` que no estaba en Git.
- Agregados 23 STL: 15 `nodo_*`, 3 `clip_*` y 5 `puck_*`. El clip sirve para el nodo y el puck.
- `hardware/README.md` y `docs/plan-firmware.md` (D1): referencias corregidas.
- `modelos/` (modelos de fabricantes) sigue en el PC, ignorada por Git.
**Verificación:** sumas MD5 iguales a las del origen y las 23 mallas cerradas (verificado). Nada impreso. Sin pruebas: no cambia código.
**Desviaciones:** la tapa frontal es la que tiene abierta la ranura del sello; la exportación anterior la traía cerrada. Las correcciones del cuerpo (hueco hexagonal) y de la tapa USB esperan la aprobación de Diego y no están aquí. La fila C-038 de `docs/plan-prototipo-ci.md` (README del CAD y BOM) queda sin archivo al que aplicarse; no se tocó.
**Pendiente / siguiente paso:** push de Diego. Actualizar cuerpo y tapa USB si aprueba las correcciones.
**Preguntas para Diego:** ninguna.
**Turno:** cerrado por Diego 2026-12-27 17:04

## B-0013 · 2026-12-29 · claude-code (Opus 5.6)
**Tarea:** puesta al día de documentos de seguridad, STL y Notion · **D##:** D98, D108, D118, D125, D126, D129, D131, D132, D133 · **Commits:** los de esta entrada
**Objetivo:** que las guías de terreno, los STL y Notion digan lo que ya está decidido e implementado.
**Hecho:**
- Aprobado por Diego en el chat; antes pidió revisar la carpeta local: sin cambios, sin commits por subir y turno cerrado.
- `docs/operacion/guia-ci.md`, `checklist-hardware-cuartel.md` y `docs/hardware-fmea.md`: "alerta térmica > 60 °C" pasa a "apagado por calor"; batería cilíndrica de `D118`; FMEA-08 según `D108` y `D131`; riesgo abierto de protección y venteo de batería, sin puntuar.
- Plantillas y runbook: preset `ShortSlow` en vez de `MediumFast`. `docs/arquitectura.md` y `docs/plan-firmware.md`: Formato 3 y migración `0006`. `hardware/README.md`: marca las carpetas que aún no existen. `scripts/configurar_nodo.py`: solo un comentario.
- `hardware/rev-a/`: cuerpo, tapa frontal, tapa USB y tapa de batería reemplazados por los vigentes del 28-12 (ocho correcciones, cilindro del mayday hacia adentro y dos surcos rellenos).
- Notion: `D131` (precisa `D108`) y `D132` (se compran 10 nodos, reemplaza `D121`) nuevas, `D133` (correcciones de `AGENTS.md`), ERS en D1–D133, P9, dos pendientes, guion, presupuesto y panel.
- `AGENTS.md` (`D133`, aprobada por Diego el 29-12): Formato 3, fases P0–P9, D1–D133+, encendido con la tapa de batería, apagado por calor, y sale la prioridad del procesador ya corregida en P9a.
- `test_p8a_puerto_privado.py` y `proto/vectores/generar.py`: la copia del contrato en `firmware/` se compara como texto. En Windows fallaba solo por CRLF contra LF; el contenido es igual.
**Verificación:** en el Windows de Diego (29-12, antes del arreglo): servidor 436 OK y 1 falla (la de CRLF), web `check` sin errores, Playwright 57/57. Arreglo probado en copia Linux con una copia en CRLF y otra en LF. MD5 de los 4 STL iguales al origen, mallas cerradas y mismas medidas exteriores que las anteriores, salvo la tapa USB, que entra 0,54 mm (verificado). `py_compile` del script. Nada impreso.
**Desviaciones:** la forma interior del cilindro del mayday no tiene comentario de Diego. Los puntajes del FMEA no se recalcularon.
**Pendiente / siguiente paso:** push de Diego. Después, FW3 (mayday) en un turno aparte.
**Preguntas para Diego:** ninguna. Diego confirmó el 29-12 la prueba corregida en su Windows y la revisión a mano de P9 (laptop, tablet y exportaciones): P9 queda en "Validado" en Notion.
**Turno:** cerrado por Diego 2026-12-29 14:34
