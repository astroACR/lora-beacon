# LoRa Beacon: contexto del proyecto (al 09-12-2026)

**Qué es.** Proyecto de título (tesis de investigación aplicada, individual, ~12 meses entre diciembre de 2026 y noviembre de 2027, UNAB) orientado a llegar al sector productivo. El autor es bombero voluntario y tiene acceso a su compañía, al GTO forestal, a una casa de humo con fuego real, al cuartel de 3 pisos y al laboratorio con horno de la universidad.

**Problema.** Darle al comandante del incidente (CI) la contabilidad automática del personal (quién está, desde cuándo, en qué estado y con qué tarea) y, en etapas posteriores, la ubicación dentro de estructuras y una herramienta de búsqueda para el equipo RIT. Complementa el SCI y el PASS; no los reemplaza (D12). La interfaz exporta los registros SCI 211 (llegadas) y SCI 204 (asignaciones).

**Alcance por versiones (D9).** Hipótesis de la tesis: H1, H3, H4 y usabilidad. H2 salió el 30-11 al pasar el ancla a brainstorming (D38).
- V1 Forestal (prioridad): wearable, repetidor de campo, gateway e interfaz del CI con mapa y cuadrillas. H1: entrega de posiciones ≥ 95 %, medida con 6 wearables reales y 4 nodos de carga que simulan hasta 20 (D22, D26). Usabilidad: SUS ≥ 70.
- V2 Estructural (etapas finales): registro manual de entrada y salida en la tablet (SIS-UBI-08, D38), piso por barómetro diferencial y LoRa en interiores. H4: piso correcto ≥ 90 %. Incluye el sellado y el corte térmico del wearable (D20).
- V3 Búsqueda RIT (etapas finales): respondedor UWB en el wearable y receptor RIT. H3: búsqueda más rápida con receptor (A/B).
- Fuera de alcance (página **Brainstorming y Fuera de Alcance** en Notion): zonas de seguridad y rutas de escape (LCES), modo evacuación (D33) y ancla de acceso (D38).
- Modo sombra en incidentes reales (T6.1): solo con una carcasa resistente, cualquiera sea la revisión (D24).

**Arquitectura.**
- Nodo base único con un selector físico tapado y marcado de 2 posiciones (D10, D37): nodo (wearable) e infraestructura. En infraestructura el equipo es gateway si tiene conexión USB de datos con el servidor local y repetidor si no; la sola alimentación por USB no lo hace gateway. El wearable es autónomo, sin teléfono ni radio.
- Identidad: cada equipo tiene un id propio (etiqueta impresa) como clave; el node_id de Meshtastic es un dato que cambia y se guarda con historial (D27).
- Radio: Meshtastic sobre LoRa 915–928 MHz, región ANZ, canal privado, EIRP ≤ 27 dBm declarado con la potencia medida. MediumFast fijo; ShortFast solo se compara en T2.1 (D19). Firmware propio basado en Meshtastic 2.7.26 (D21; se evalúa 2.8 antes de G1).
- Mayday (D28): mensaje directo al gateway con la confirmación nativa de extremo a extremo, más difusión de respaldo en el canal privado. Cada activación lleva un id aleatorio de 32 bits que se repite en sus copias y en su cancelación (D50).
- Mensajes propios (D60–D62): puerto privado 300 de Meshtastic, formato 1 en `proto/lorabeacon.proto` (mayday, cancelación, latido, inmovilidad y térmica). La temperatura interna viaja en el latido (D61). El gateway anuncia su node_id y su clave pública al abrir el incidente, y al asignar cada wearable se comprueba que la tenga (SW-INT-03 y 04).
- Cancelación y cierre del mayday (D31): el bombero cancela con una nueva pulsación de 5 s, aceptada pasados 5 s desde la activación (T_cancel, T_bloqueo; por validar en T1.6); queda "cancelado por bombero". Solo el botón "Emergencia superada" lo cierra en la tablet, tras elegir "Confirmado por" (SIS-UI-06, SIS-CON-10 y 11, SW-CON-05).
- Repetidor de campo (D11, D29): lo instala el operador de RF, autonomía ≥ 4 h, rol ROUTER, antena de 5,8 dBi y altura. En V1 va protegido (dentro del carro o bajo techo, con la antena afuera) y en trípode solo con buen tiempo.
- Servidor local: la laptop del puesto de mando (ya existe, con sus cargadores) corre Python + SQLite con el nodo gateway por USB. La interfaz se ve por la WiFi local, sin internet, con mapas descargados previamente: en la laptop por su navegador en `localhost`, y en la tablet con una app Android (Capacitor) que trae la interfaz incluida y encuentra el servidor por mDNS, con un QR de respaldo; sin certificados ni dominio (D40, SW-UI-01). Si la interfaz pierde el servidor, lo avisa aparte del aviso del gateway (SIS-INT-04).
- Stack del prototipo (D39, precisa D6): servidor con FastAPI + uvicorn, SQLite con aiosqlite sin ORM y migraciones SQL con PRAGMA user_version; interfaz con Svelte 5 + Vite + TypeScript + Tailwind v4 empaquetado y mapa MapLibre GL + PMTiles con grilla UTM; SSE hacia la interfaz y REST para las acciones (Anexo B4). Nada se pide fuera de la red local. Modelo de datos en el Anexo B3: 21 tablas (12 de `0001`/D41, `despliegue` de `0002`/D56, `clima`/`pm_posicion`/`infra_posicion` de `0003`/P7, `companias`/`voluntarios` de `0004`/D90 y `cuerpo`/`oficialidad`/`especialidades` de `0005`/D92–D93).
- Interfaz: perfiles sin inicio de sesión (CI, ayudante general, operador de RF); apertura de incidente no bloqueante (D90, actualiza D32) e identidad en 3 capas (`node_id` por compañía → caracterización opcional por `numero_servicio` contra padrón offline `.xlsx` sin datos médicos, D92 → cuadrilla opcional); coexistencia con y sin wearable (`sin_equipo`, 1 beacon por líder con badge `×N` o cuadrillas sin tracking RF más conteo `+N` sin nominar, D93); vista Compañía/Cuadrilla con oficiales por clave radial, multipantalla (D88–D89), tiempo desplegado, estado y recorrido; aviso de modo sombra; modos claro y oscuro de alto contraste, rojo reservado al mayday, parpadeo ≤ 3 destellos/s y beep (D34); clima de la estación portátil del puesto de mando (D35); coordenadas en UTM WGS-84 (D36). Se diseña en Figma con el plan U0–U6 (D30, docs/handoff-ui.md).
- Parámetros clave: T_latido 60 s, K_latido 2 y T_gracia 15 s (SIN REPORTE a los 135 s, D42), T_inmóvil 150 s, D_mov 12 m, alerta térmica a 60 °C, T_rastro 30 min por defecto, T_cancel 5 s, T_bloqueo 5 s.

**Hardware por revisiones (D18, D23).** Las fichas están en el Anexo A de la ERS.
- Rev A (ficha A.1): kit WisBlock (RAK19007 + RAK4631 + GNSS RAK12501 + acelerómetro RAK1904, ~$47.500 sin IVA) con LiPo. Sin T1000-E (D3).
- Rev B (ficha A.2): base propia con los módulos WisBlock, energía LiFePO4 y DWM3001C. Plataforma final de la tesis. Traspaso del diseño en docs/handoff-pcb-revb.md.
- Rev C (ficha A.3): PCB propia (KiCad) con RAK4630, L76K, LIS3DH, LPS22HB, DWM3001C, BQ25170 y MAX17260. Trabajo futuro.
- UWB (D17): el wearable solo responde distancia (TWR) con 1 antena; el ángulo (PDoA) lo mide el receptor RIT (QM33120WDK1).
- Carcasa resistente por escenario (D25): en forestal, caja comercial IP67 de policarbonato o nylon con sellado, Clase I y corte térmico; en estructural, además Clase II, con ULTEM 9085 por servicio externo. El PETG y el ASA solo sirven para prototipos de banco.
- Montaje en pechera o arnés sin modificar el EPP (casco descartado por MSA). El montaje forestal se definirá con el GTO (opción: mochila de hidratación).

**Contexto operativo.** Una compañía de ~70 voluntarios, con unos 20 por incidente; ERA MSA G1/M7. Distancias: forestal > 200 m; estructural ≤ 50 m (domicilio) y ≤ 100 m (industria). La temporada de incendios forestales es más intensa entre enero y marzo.

**Documentos y jerarquía.**
- **Notion (fuente única viva de gestión):** [LoRa Beacon — Centro de Proyecto](https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3). Contiene la [ERS Viva (LB-SRS, ISO/IEC/IEEE 29148)](https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407), **Decisiones (Anexo F, D1–D93+)**, **Hitos y Tareas (`T0.1–T7.1`)**, **Bitácora de Pruebas**, **Presupuesto y BOM**, **Pendientes y Validación GTO (Anexo H)**, **Presentación Comandancia** y **Brainstorming y Fuera de Alcance**. Ante cualquier diferencia, manda la ERS Viva en Notion.
- **Repositorio Git (código, contratos y guías técnicas):**
  - Plan del prototipo del servidor local y la interfaz del CI (`T1.2–T1.4`, fases `P0–P8`): `docs/plan-prototipo-ci.md` (prompt en `docs/prompt-prototipo-ci.md`).
  - Traspaso de UI y plan UX en Figma: `docs/handoff-ui.md`. Traspaso de la PCB Rev B: `docs/handoff-pcb-revb.md`.
  - Firmware: plan de implementación (`FW0–FW7` y pruebas de banco `B-01` a `B-11`) en `docs/plan-firmware.md`; contrato hacia los nodos en `docs/handoff-firmware.md`; mensajes propios y vectores en `proto/`; prompt en `docs/prompt-firmware.md`.
  - Arquitectura, API y operación en terreno: `docs/arquitectura.md`, `docs/api/`, `docs/operacion/` y `docs/plantillas/`.
- Regla de frontera: nunca duplicar copias de gestión en Git ni subir secretos (`*.local.*`, `*.jks`) o PII real de voluntarios.

**Estado del prototipo del CI (al 09-12-2026).** `P0–P5`, `P6` (mapa offline PMTiles + relieve + satelital), `P7` (vista RF, clima, cierre, exportación SCI 211/204 y reproducción), `D88–D89` (multipantalla) y `P8a` (ingesta Meshtastic sin hardware, formato 1, inventario y gateway virtual) terminadas. `P5b` (app Android Capacitor) implementada en código, pendiente de compilar `.apk` y prueba física en tablet. Rediseño operativo CBP Peñaflor (`D90–D91`, migración `0004`, `PanelPersonal` y `numero_servicio` en `Latido`), pivote nacional `.xlsx` (`D92`, migración `0005`, `ModalCuerpo.svelte`), coexistencia híbrida con/sin wearable (`D93`) y rediseño dinámico de `--demo` implementados. Queda `P8b` (nodos reales, espera `FW0–FW1` / `T1.1`).

**Pendientes al 09-12-2026.**
- Presupuesto: revisar saldo y préstamos de equipamiento de laboratorio (analizador de espectro, VNA, medidor de consumo) en la base **Presupuesto y BOM** en Notion.
- Reunión con la operativa del GTO (`T0.7`, ver **Pendientes y Validación GTO** en Notion): montaje forestal, formato oficial SCI 211/204, estación meteorológica, zona UTM y dígitos, `T_zona` por defecto y mínimo de integrantes por cuadrilla.
- Firmware (`docs/plan-firmware.md`, fases `FW0–FW7`): crear fork y submódulo `firmware/`; resolver huecos del kit WisBlock (botón, indicador y selector con detección de USB de datos, D37); verificar que el sensor interno de temperatura del nRF52840 cumple CAP-TEMP (D61, PV); definir envío de posición GNSS del gateway (D76) y del repetidor (D46).
- Red del puesto de mando (D40): router o hotspot, quién lo administra, qué tablets se usan (en **Pendientes y Validación GTO** en Notion). Compilar `.apk` de `P5b` y verificar plugins (mDNS, lector QR) 100 % sin internet.
- Elegir la caja IP67 forestal y cotizar el ULTEM estructural (D25). Probar en banco el mayday sin la clave del gateway (D28). Validar `T_cancel` y `T_bloqueo` y los patrones de vibración (T1.6). Verificar en la app de la tablet y en el navegador de la laptop que el beep suena desde el primer mayday.
- Protección de datos: la Ley 21.719 rige desde el 15-10-2027 (Ley 21.855); el comité de ética sigue siendo el requisito para G0.
- Externos (respuesta esperada hacia enero de 2027): comité de ética, comandancia, MSA y fabricante del chaquetón, permiso experimental de SUBTEL.
- Profesor guía por asignar.

**Cómo trabajar en este proyecto.**
- Corrige las ideas incorrectas, cita fuentes y marca la confianza: verificado, inferencia, evidencia limitada o por verificar.
- No cambies decisiones ni alcance sin preguntar. Cada decisión nueva va como fila nueva en el Anexo F de la ERS.
- Los requisitos no dependen de la plataforma: un hardware nuevo se agrega como ficha nueva (Anexo A), no como requisitos nuevos.
- En las decisiones de hardware, presenta comparaciones técnicas desglosadas con una recomendación.
- Escribe en español chileno con "tú". Responde en el chat y crea documentos solo cuando se pidan.
