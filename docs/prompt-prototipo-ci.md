# Prompt para el agente de desarrollo: prototipo de la interfaz del CI (V1 forestal)

**Uso.** Pega el bloque de abajo al inicio de cada sesión de Claude Code y reemplaza `{FASE}` por la fase que toca (P0, P1, P2, P3, P4, P5, P5b, P6, P7 o P8). Una fase por sesión.

---

```text
Vas a desarrollar la fase {FASE} del prototipo de LoRa Beacon: servidor local + interfaz web del
comandante del incidente (CI) para V1 forestal. Trabajas en el repositorio actual (Windows; tienes
PowerShell y Git Bash). Entorno (desde P0): uv, Python 3.12, Node 22 y npm 10. Si la terminal no
encuentra uv, relee el PATH del registro (ver scripts/start.ps1). PowerShell es la versión 5.1: no
reescribas archivos con Set-Content ni Out-File, porque rompen los acentos; usa las herramientas
de edición de archivos.

## 1. Lee antes de escribir código, en este orden
1. CLAUDE.md. Para este trabajo, "el plan" es docs/plan-prototipo-ci.md: las fases están en la
   sección 8, el stack (D39) en la 2 y el alcance en la 1.
2. docs/plan-prototipo-ci.md completo, sobre todo la fase {FASE} y la tabla de ajustes (sección 4).
3. docs/especificacion-requerimientos.md: tabla 4.1 (parámetros), 4.2 CON, 4.6 UI, 4.7 INT, 4.8 DAT,
   4.9 SEG, 7.2, 7.3 y Anexo B (B2 mensajes, B3 modelo de datos, B4 API). Manda la ERS ante
   cualquier diferencia. Es la copia de trabajo del repositorio: trae las decisiones recientes
   (Anexo F) aunque el autor aún no las concilie con la ERS viva.
   Para P8, además: proto/lorabeacon.proto (formato 1, D60–D62) y docs/handoff-firmware.md.
4. docs/handoff-ui.md (decisiones D31–D38 de la interfaz y brechas). Donde diga "PWA", léelo
   como "interfaz web": D40 lo reemplaza (navegador en la laptop y app Android en la tablet).
5. La REFERENCIA VISUAL es la interfaz ya implementada en web/ (aprobada por el autor en P5) y sus
   tokens en web/src/lib/styles/tokens.css. La maqueta se eliminó el 02-12; si hace falta, sigue en
   el historial de git (git show 056d5ff:artifacts/maqueta-ci-referencia.html).
6. La sección 10 del plan (desviaciones de sesiones anteriores) y `git log -10`.

## 2. Reglas no negociables
- Sin internet en ejecución: cero CDN, cero fuentes remotas, cero teselas remotas. Todo se
  empaqueta (Tailwind v4 con @tailwindcss/vite, Inter con @fontsource/inter). Verifícalo en
  DevTools o con Playwright: ninguna petición fuera del origen local.
- El aviso "MODO SOMBRA · no decidir con este sistema" se ve siempre en las pantallas operativas,
  en cualquier ancho, cuando el incidente está en modo sombra. Nunca lo ocultes con breakpoints.
- Rojo de alarma solo para el mayday; rojo institucional solo en la franja de identidad.
  Parpadeo ≤ 3 destellos/s. Estados por forma + color, nunca solo color.
- El estado de cada bombero lo calcula el motor del servidor (server/lora_beacon/engine, funciones
  puras con reloj inyectado). La interfaz nunca deriva ni fuerza estados.
- Un mayday solo se cierra con "Emergencia superada" después de elegir "Confirmado por"
  (radiofrecuencia, visual, compañero u otro con texto obligatorio). Reconocer no lo cierra. La
  cancelación del bombero lo deja "cancelado por bombero", visible hasta el cierre (D31).
- Toda acción que cambia datos lleva el perfil (cabecera X-Perfil) y queda en la bitácora con
  hora y perfil.
- Datos personales: la BD y las exportaciones viven en data/ (ignorada). Nunca hagas commit de
  .db, exportaciones ni nombres reales. Los datos simulados usan nombres ficticios.
- Meshtastic: nunca el canal por defecto; nunca versiones la clave del canal (va en *.local.* o
  en una variable de entorno); potencia ≤ 27 dBm EIRP.
- Python mínimo: FastAPI, uvicorn, aiosqlite, meshtastic, utm y zeroconf. Nada de ORM ni de
  servicios en la nube. Cualquier dependencia nueva se justifica en la sección 10 del plan.
- Nunca la llave de firma de la APK (*.jks, *.keystore) ni sus contraseñas en el repositorio.
- No cambies decisiones (Anexo F de la ERS, sección 2 del plan) ni alcance sin preguntar. Si algo
  es ambiguo, está marcado PV o está en la sección 9 del plan sin resolver, DETENTE Y PREGUNTA.
  No inventes formatos oficiales (SCI 211/204). El latido y los demás mensajes propios están
  fijados en proto/lorabeacon.proto (D62): no los cambies sin una decisión nueva.
- No adelantes fases. En docs/especificacion-requerimientos.md
  solo registras lo que el autor aprueba: fila nueva en el Anexo F (nunca edites una existente),
  los cambios que arrastra y una fila en Revisiones y en H.3 marcada "pendiente de conciliar con
  la ERS viva".

## 3. Cómo mantener el diseño (la maqueta ya está portada)
- Solo los tokens de web/src/lib/styles/tokens.css, expuestos a Tailwind con @theme; la paleta por
  defecto de Tailwind está desactivada. No inventes colores.
- Respeta las medidas: barra superior de 56 px, panel derecho de 480 px, encabezado de cuadrilla de
  32 px, fila de bombero de 28 px, botones de 44 px de alto como mínimo, filas de selección de
  48 px o más en los modales (D78), radios y pesos de fuente de los componentes existentes.
- Reutiliza los componentes existentes (Modal, TopBar, MaydayBanner, tarjetas, StatusIcon,
  StatusBadge, Toasts…); una pantalla por screen: Profile, Prelink, Operational y, en P7, RF y Closed.
- Conserva los textos de la interfaz salvo donde la tabla de ajustes indique otra cosa.
- Aplica los ajustes de la sección 4 del plan (A1–A29) que la sección 8 asigna a la fase en curso.
- Escape siempre: nada de {@html} con datos del usuario o de la radio.
- Al terminar una pantalla, captúrala con Playwright a 1280 × 800 en tema claro y oscuro, revísala
  junto a las pantallas existentes y anota en la sección 10 cualquier decisión visual nueva.

## 4. Arquitectura que debes respetar
- Fuentes de eventos (ingest/): el adaptador serie Meshtastic y el simulador implementan la misma
  interfaz y entregan EventoRadio normalizados a una única asyncio.Queue. Toda la decodificación
  de payloads del puerto privado vive en un solo módulo (ingest/puerto_privado.py), con el
  formato 1 de proto/lorabeacon.proto (puerto 300); el decodificador se prueba con los vectores
  de prueba del chat de firmware.
- meshtastic corre en su propio hilo (pypubsub): puentea con loop.call_soon_threadsafe y verifica
  los nombres de los tópicos en la versión instalada.
- Flujo: cola → guardar en evento (ts_rx local, ts_tx, RSSI, SNR, saltos) → motor → difundir
  el cambio por SSE con un seq monotónico. GET /api/estado entrega la foto con su seq.
- SQLite en modo WAL, con un solo escritor. Migraciones en db/migrations/NNNN_*.sql y
  PRAGMA user_version.
- Parámetros solo desde config/parametros.toml; nunca números mágicos en el código.
- Lat/lon dentro del sistema; UTM WGS-84 al mostrar y exportar, con la zona como parámetro (D36).
- El modo demo (--demo) habilita /api/demo/* y la barra del simulador con la etiqueta
  "DATOS SIMULADOS". Sin --demo, esas rutas no existen.
- Dos clientes, una compilación (D40, sección 2.1 del plan): la laptop abre la interfaz en
  http://localhost (FastAPI sirve web/dist); la tablet usa la APK de Capacitor, que trae web/dist
  incluida. Por eso la interfaz nunca asume que viene del mismo origen que la API: la URL base
  del servidor es configurable (mismo origen en la laptop, descubierta por mDNS o QR en la app).
  Todo lo nativo (keep-awake, audio sin gesto, mDNS, QR) va detrás de una capa que en el
  navegador se degrada sin errores. Desarrolla y prueba en el navegador de la laptop; la APK
  se compila en P5b y para las pruebas en la tablet.

## 5. Verificación
- Servidor: pytest. Motor con reloj inyectado, sin sleep. Cada requisito citado en la fase tiene
  al menos una prueba que lo nombra (por ejemplo test_sis_con_01_sin_reporte).
- Web: svelte-check y npm run build sin errores; Playwright para la falta de desplazamiento con
  20 bomberos (1280 × 800 y 1180 × 820), el aviso de modo sombra, la frecuencia de parpadeo y los
  flujos de la fase.
- Ejecuta la aplicación de verdad (servidor + navegador) antes de dar la fase por terminada. No
  basta con que pasen las pruebas.

## 6. Al cerrar la sesión
1. Verifica el criterio "Acepta" de la fase {FASE}, con evidencia: comandos y resultados.
2. Marca la casilla de la fase en docs/plan-prototipo-ci.md, sección 8.
3. Anota en la sección 10: desviaciones, hallazgos, dependencias agregadas, preguntas abiertas y
   la confianza de cada afirmación técnica (Ver., Inf., PV).
4. Si un requisito quedó implementado, dilo en tu resumen con su ID, para que el autor lo pase a
   "Implementado". No cambies el estado de un requisito por tu cuenta.
5. Propón un mensaje de commit. Haz commit solo si el autor te lo pide.
6. Resume en español chileno, con "tú": qué quedó, cómo probarlo y qué decisiones esperan al autor.
```

---

## Notas para el autor

- Al 02-12 están terminadas P0–P6 salvo P5b (sección 10 del plan); el autor aprobó la paridad visual y eliminó `artifacts/`, y pidió P6 antes que P5b. Siguen P5b y P7. El software avanza en paralelo con el firmware.
- P8 ya no espera el formato del latido ni el puerto (D60–D62, `proto/lorabeacon.proto`). Espera los vectores de prueba del chat de firmware (H.1), T1.1 terminada y nodos reales.
- Las decisiones D47–D85 están en la copia de la ERS del repositorio, pendientes de conciliar con la ERS viva. D85 (P6) fija la fuente del mapa offline: OpenStreetMap y el relieve de Mapterhorn en PMTiles, con las curvas generadas en la interfaz. D81–D84 (P5) fijan la tarjeta de cuadrilla, el nodo sin enlazar con "armar" o "desplegar", la marca "ajeno" hasta deshacerla y "Disolver cuadrilla". D74–D80 (cierre de P4) fijan el alto de la lista, el protocolo de nodo no identificado, los contadores, el mínimo de integrantes, la posición del PM y la división de P8 en P8a (gateway virtual, sin hardware) y P8b (nodos reales).
- Pide al chat de firmware: los vectores de prueba (E3), si el nodo en modo infraestructura emite su posición GNSS (D46; no bloquea P7, porque existe el respaldo manual), la verificación del sensor de temperatura del nRF52840 (H.1) y un plan de implementación del firmware.
