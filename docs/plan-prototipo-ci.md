# Plan del prototipo de la interfaz del CI y el servidor local (V1 forestal)

Versión 0.11, 23-12-2026 (0.10 del 09-12): agrega la fase P9 de conciliación (`D103–D128`, secciones 8 y 10), terminada en P9a–P9d; las decisiones viven desde el 17-12 en la base Decisiones de Notion (la ERS del repositorio se borró el 04-12). Estado al 09-12: **en ejecución; P0–P5, P6, P7, D88–D89, P8a, rediseño operativo CBP Peñaflor (`D90–D91`, migración `0004`, `PanelPersonal`), pivote nacional `.xlsx` (`D92`, migración `0005`, `ModalCuerpo`), coexistencia con/sin wearable (`D93`) y `--demo` dinámico terminadas; P5b implementada en código (Opción 1, pendiente compilar `.apk` y prueba física en tablet)**. Aprobados por el autor: stack (D39), clientes (D40), modelo de datos (D41), parámetros y reglas (D42–D89), rediseño CBP (D90–D91) y pivote nacional + coexistencia (D92–D93). Queda pendiente `P8b` (nodos reales, espera `FW0–FW1` / `T1.1`).
Manda la **ERS Viva** en Notion (https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407). Ante cualquier diferencia con este plan, manda la ERS.
Confianza: **Ver.** verificado con fuente, **Inf.** inferencia, **PV** por verificar.

## 1. Objetivo

Construir el prototipo funcional de V1 forestal: servidor local (ingesta, motor de estados, SQLite, API) e interfaz web del CI. La interfaz porta el diseño de la maqueta preferida (`artifacts/maqueta-ci-referencia.html`), ajustado a la ERS.

Cubre las tareas **T1.2** (ingesta: primero con simulador y después con el gateway real), **T1.3** (motor de estados) y **T1.4** (interfaz del CI), y aporta al hito **G1** ("20 nodos simulados sin desplazamiento"). Es también la base de la etapa U5 del plan UX (interfaz con datos simulados: en el navegador de la laptop y en la app de la tablet, D40) y de la evaluación SUS (T6.2).

**Fuera de este plan:** firmware de los nodos (T1.1, T1.6), V2 (registro manual de entrada y salida, piso), V3 (RIT), zonas de seguridad y rutas de escape (D33) y gateways secundarios.

## 2. Stack (D39, aprobado por el autor el 30-11-2026)

Toma las recomendaciones de la imagen (FastAPI, SQLite, Svelte o React + Vite, MapLibre o Leaflet) y en cada fila elige una opción. Ninguna cambia D6 (Python + SQLite + web local): solo la concreta. Registrada en la ERS viva el 30-11-2026 (Anexo F, B4 y H.1).

| Capa | Elección | Alternativa | Motivo | Conf. |
|---|---|---|---|---|
| Ingesta y API | **FastAPI + uvicorn** | Flask; `http.server` | Es asíncrono: lee el serie y sirve SSE a la vez (SW-INT-02). La librería `meshtastic` entrega paquetes por `pypubsub` en un hilo propio, y se puentean a asyncio con `loop.call_soon_threadsafe` | Inf. |
| Base de datos | **SQLite con aiosqlite, sin ORM**; migraciones SQL numeradas con `PRAGMA user_version`; modo WAL | SQLAlchemy + Alembic | Son 21 tablas (12 de `0001`/D41 + migraciones `0002`–`0005` hasta `D93`). CLAUDE.md pide "lo mínimo para la web", y `user_version` cumple SW-DAT-02 sin sumar dependencias | Inf. |
| Interfaz | **Svelte 5 + Vite + TypeScript + Tailwind v4** (empaquetado) | React + Vite | La maqueta es HTML con plantillas y un estado global, y pasa casi 1:1 a componentes Svelte. Svelte escapa el texto por defecto: la maqueta usa `innerHTML` con nombres en texto libre (SW-ASG-02), un riesgo de inyección. Además, el paquete para la tablet es más liviano. React sirve igual si prefieres su ecosistema | Inf. |
| Mapa | **MapLibre GL JS + PMTiles** (un archivo por zona, servido por FastAPI con peticiones `Range`), más una capa propia de grilla UTM | Leaflet con teselas raster | Con teselas vectoriales las curvas de nivel se recolorean para los modos claro y oscuro (D34); un raster queda fijo. PMTiles es un solo archivo, cómodo de llevar a la laptop | Inf. |
| Tiempo real | **SSE** (servidor → interfaz) + **REST** (acciones) | WebSocket | El flujo es de un solo sentido (B4). EventSource se reconecta solo y reenvía `Last-Event-ID`, lo que sirve para "traer las últimas actualizaciones" (SW-UI-08) | Ver. (estándar HTML) |
| UTM | `utm` (Python puro) en el servidor; `proj4` en la web solo para dibujar la grilla | `pyproj` | `pyproj` trae binarios de PROJ, más pesados de lo necesario | Inf. |
| Fuente tipográfica | Inter con `@fontsource/inter` (local) | Google Fonts | Funciona sin internet (SIS-INT-01) | Ver. |
| Entorno | `uv` (Python 3.12), `npm` | pip + venv | Archivo de bloqueo reproducible | — |
| App de la tablet (D40) | **Capacitor** (Android), con plugins de keep-awake, descubrimiento mDNS/NSD y lector QR; `zeroconf` en el servidor | Navegador por HTTP; HTTPS con CA local; dominio con certificado público | Ver la sección 2.1 | Inf. |

### 2.1 Clientes de la interfaz (D40, aprobado por el autor el 30-11-2026)

Un navegador solo habilita el service worker, Wake Lock y la instalación como app en un contexto seguro (Ver., MDN). Una tablet que abre `http://192.168.x.x` no lo es. Para no depender de certificados, de un dominio ni de internet, la interfaz tiene dos clientes. Ambos usan la misma compilación de Svelte:

| Cliente | Cómo abre la interfaz | Qué resuelve | Conf. |
|---|---|---|---|
| Laptop del PM | Navegador en `http://localhost:<puerto>`, servido por FastAPI | `localhost` cuenta como contexto seguro: service worker y Wake Lock disponibles | Ver. |
| Tablet Android | App con **Capacitor** que trae `web/dist` incluida y se instala a mano | La interfaz vive en la app: se ve sin servidor ("sin conexión con el servidor"). Pantalla encendida con un plugin nativo (keep-awake) y audio sin toque previo con un ajuste nativo del WebView | Inf.; el audio, PV |

Detalles que fija D40:
- **Conexión.** La app usa el origen `http://localhost` (`server.androidScheme: 'http'`) y permite tráfico HTTP hacia la red local (`server.cleartext: true`). FastAPI acepta ese origen por CORS. PV: probar en la tablet que el WebView no bloquee las peticiones ni el SSE.
- **Descubrimiento.** El servidor se anuncia por mDNS/DNS-SD (`_lorabeacon._tcp`, con la librería `zeroconf`). La app lo busca con NsdManager de Android, a través de un plugin. El respaldo es un código QR que muestra la laptop (en la vista RF), y el último recurso es escribir la dirección. La app recuerda el último servidor y vuelve a buscarlo al reconectar. Inf.
- **Versiones.** `GET /api/version` publica la versión del contrato B4. Si no es compatible, la app muestra "Actualiza la app de la tablet" y no opera. Inf.
- **Sin internet en ningún plugin.** Cada plugin se verifica con los datos móviles y el WiFi con internet apagados. Algunos lectores QR descargan su modelo la primera vez. PV.
- **Firma.** La llave (`*.jks` o `*.keystore`) va fuera del repositorio y con respaldo: si se pierde, la app no se puede actualizar encima de la versión instalada. Ver.
- **Solo Android.** Un iPad exigiría pasar por la App Store o TestFlight. Ver.
- **Red.** El sistema usa el router o hotspot del PM, si existe (PV con el GTO), o el hotspot de la laptop. Nunca depende de una conexión 4G o a internet.
- **Descartado:** el dominio propio con certificado público (queda en **Brainstorming y Fuera de Alcance** en Notion) y el HTTPS con CA local en las tablets.

## 3. Qué se porta de la maqueta tal cual

Estos elementos se copian con sus valores exactos:
- Tokens U2: primitivos y variables semánticas de los modos claro y oscuro.
- Barra superior de 56 px con la franja institucional, que es el único uso del rojo institucional.
- Banner de mayday con 3 estados: activo (parpadeo), reconocido y cancelado por bombero (borde punteado), sobre la columna del mapa y no a todo el ancho, para que la lista de 480 px quede entera (SIS-UI-01; aprobado por el autor el 01-12).
- Panel derecho de 480 px: encabezado de cuadrilla de 32 px con "Rotar", filas de 28 px con el líder primero (★) y columnas de latido y tiempo desplegado.
- Íconos por forma, nunca solo por color: círculo (OK), triángulo (inmóvil), rombo (apagado por calor, D126), círculo punteado (sin reporte) y anillo ámbar (batería baja).
- Botones de 44 px de alto, toasts en lugar de `alert()` y modales de cierre de mayday, armado de cuadrilla, nodo tardío y cierre de incidente.
- Pantallas: perfil, enlace previo, vista operativa, vista técnica RF y cierre con exportación y reproducción.
- El motor de audio (Web Audio) con patrones distintos para mayday y cancelación, desbloqueado al elegir el perfil.

## 4. Qué se ajusta respecto de la maqueta

| # | En la maqueta | Ajuste | Requisito | Conf. |
|---|---|---|---|---|
| A1 | Tailwind y la fuente Inter por CDN | Se empaqueta todo localmente; ninguna petición sale de la red local | SIS-INT-01, SW-UI-01 | Ver. |
| A2 | Aviso de modo sombra con `hidden sm:inline-flex` (se oculta en pantallas angostas) | Siempre visible, en todo tamaño y pantalla operativa | SIS-SEG-01, SW-SEG-01 | Ver. |
| A3 | Casilla "Operar en modo sombra" en la pantalla de perfil | Pasa a ser un atributo del incidente al abrirlo (`incidente.modo_sombra`) y no se cambia durante el incidente | B3, SIS-SEG-01 | Inf. |
| A4 | El usuario elige entre "incidente abierto" y "nuevo" | Lo decide el servidor: si hay un incidente abierto, tras el perfil va directo a la operativa; si no, al enlace previo | SW-UI-07, SW-UI-08 | Inf. |
| A5 | Estados calculados en el navegador con `setInterval`; al cerrar un mayday, `status = 'ok'` a mano | El motor de estados del servidor calcula todo; la interfaz solo muestra y envía acciones | SW-CON-03 | Inf. |
| A6 | Un solo mayday a la vez | Varios simultáneos: banners apilados por grupo (activos sin reconocer, reconocidos y cancelados por el bombero) y, dentro de cada grupo, el más antiguo arriba | SIS-CON-02 | Inf.; aprobado 30-11 (D44) y precisado 01-12 (D65) |
| A7 | Con el mayday activo solo se ofrece "Reconocer" | "Reconocer" como acción principal y "Cerrar mayday" como secundaria, porque SIS-CON-11 permite cerrar desde activo, reconocido o cancelado | SIS-CON-09, 10, 11 | Ver. (ERS) |
| A8 | "Posición hace X" usa la edad del latido | Se separan: el estado depende del último contacto y la antigüedad de la posición es un dato aparte | SIS-CON-01, SIS-UBI-02 | Ver. (brecha del traspaso) |
| A9 | Tiempo desplegado y alerta "Rotar" solo por cuadrilla | Tiempo por bombero desde que el CI despliega su cuadrilla (o desde que entra a una ya desplegada) hasta que la repliega, con alerta T_zona por bombero; cada despliegue parte de cero (D58). El encabezado muestra el de la cuadrilla y las acciones "Desplegar" y "Replegar". En la fila, la alerta se ve como el tiempo desplegado en ámbar con un ícono de reloj (forma + color); "Rotar" sigue en el encabezado (autor, 01-12) | SIS-CON-05, D56, D58 | Aprobado 01-12 (D56, D58) |
| A28 | Cuadrillas en un orden fijo | El CI las reordena en la lista; una cuadrilla nueva queda al final | SW-UI-06, D57 | Aprobado 01-12 (D57) |
| A10 | En el mapa solo se inspecciona | Selección también desde el mapa: la tarjeta de inspección abre "Armar cuadrilla". La selección se hace en un modal con filas de al menos 48 px, usable con guantes; la lista no lleva casillas (D78) | SW-ASG-01 | Ver. (ERS); ajustado 01-12 (D78) |
| A11 | Nodo tardío: el compañero solo sale de los bomberos en el PM | Cualquier bombero puede ser compañero; el mínimo de integrantes es el parámetro N_mín_cuadrilla = 5 (D74). Una cuadrilla más chica se arma y se despliega con un aviso, sin bloqueo (D80) | SW-ASG-05 | Aprobado 01-12 (D74, D80); valor PV con el CI |
| A12 | Hora de llegada fija "11:22" en el SCI 211 | La llegada de cada bombero: el primer paquete de cualquiera de sus equipos en el incidente; un cambio de equipo no crea otra llegada. La primera recepción de cada nodo va aparte, en la vista RF | SIS-CON-04 | Aprobado 01-12 (D64) |
| A13 | Los tres botones exportan la bitácora | SCI 211 desde llegadas, SCI 204 desde cuadrilla, miembros y tarea, registro completo desde `evento` y registro de despliegues desde `despliegue` y `miembro_cuadrilla` (D58). Formato **provisorio** (ejemplos de CONAFOR) con esa marca en el archivo hasta T0.7 | SIS-DAT-02, SW-DAT-03 | PV |
| A14 | Mapa SVG dibujado a mano y zona "19H" fija | MapLibre + PMTiles con grilla UTM; sin teselas, solo grilla. Zona y dígitos como parámetro | SW-UI-04, SIS-UBI-07, D36 | PV (zona) |
| A15 | Clima fijo | Ingreso manual con hora de lectura y perfil, detrás de un adaptador que después lee la estación | SW-UI-11, D35 | PV |
| A16 | Uso del canal fijo (14,2 %) | `channel_utilization` y `air_util_tx` de DeviceMetrics, comparados con U_canal | SIS-RAD-03, B2 | Ver. (B2) |
| A17 | Repetidores en posiciones fijas del código | Telemetría real. La posición sale del GNSS del nodo si el firmware la emite en modo infraestructura; si no, la marca el operador de RF en el mapa. El PM se marca a mano, con la opción de tomar la posición del GNSS del gateway (D76) | SW-UI-05 | Criterio aprobado 30-11 (D46); PM cambiado 01-12 (D76); el firmware debe emitir el GNSS del gateway |
| A18 | La barra del simulador siempre visible | Solo con `--demo`, con la etiqueta "DATOS SIMULADOS". El simulador inyecta en la misma cola que la ingesta real, así que prueba el motor de verdad | SIS-SEG-01 | Inf. |
| A19 | `innerHTML` con texto libre | Componentes con escape automático | Seguridad | Ver. |
| A20 | Audio desbloqueado solo al elegir perfil | En la app de la tablet, el audio queda habilitado sin gesto (ajuste nativo, D40). En el navegador de la laptop, al recargar (SW-UI-08) no hay gesto previo: un chip permanente "Activar sonido" en la barra hasta el primer toque. El perfil se guarda en `sessionStorage` | SW-UI-09 | Inf.; aprobado 30-11 (D45); el audio nativo, PV |
| A21 | Reproducción por porcentaje | Línea de tiempo real desde `evento.ts_rx`, con la hora en el control | SW-DAT-04 | Inf. |
| A22 | Enlace previo con batería y clave simuladas | Batería desde la telemetría; clave del gateway desde el campo `clave_gateway` del latido (D62) | SIS-CON-07, SW-INT-03 | Formato fijado 01-12 (D62); PV en banco |
| A23 | Vista RF con "Posición infraestructura" en texto fijo | Modo según lo informe cada nodo en su latido | SIS-CON-08, D37 | Ver. (ERS) |
| A25 | No existe el nodo no identificado | Aviso "No identificados" en la columna del mapa, bajo los banners (D78; en P4 quedó arriba de la lista), marcador "?" en el mapa, banner de mayday "Equipo no identificado · !node_id", pista automática, marca "ajeno" (sección plegada; sus maydays nunca se ocultan) y acción "Identificar nodo" (equipo registrado o nuevo). Ver `docs/protocolo-nodo-no-identificado.md` | D47, D77, SW-ASG-06 | Protocolo aprobado 01-12 (D77) |
| A26 | El mayday solo existe dentro de un incidente | Un mayday sin incidente abierto se muestra y se gestiona igual, también en las pantallas de perfil y de enlace previo | D48 | Aprobado 01-12 |
| A27 | "Cerrar incidente" siempre disponible, aunque haya un mayday | Deshabilitado mientras haya maydays sin cerrar, con el motivo a la vista; el servidor también lo rechaza | D49 | Aprobado 01-12 |
| A29 | Contadores de la barra por bombero | El contador de mayday cuenta las alarmas sin cerrar (también las de un nodo no identificado o sin incidente); "en alerta" cuenta mayday, sin reporte, inmóvil, térmica y batería baja, sin T_zona ni equipos sin enlazar. Los contadores no filtran la lista | SIS-CON-02, D66, D75 | Aprobado 01-12 (D66, D75) |
| A24 | Solo existe el aviso del enlace con el gateway | Aviso aparte "Sin conexión con el servidor · hace X s", cuando cae el SSE de la propia interfaz. Los datos que quedan en pantalla se marcan como antiguos | SIS-INT-04 (aprobado por el autor el 30-11) | Inf. |

## 5. Reglas del motor de estados

E2 y E3 fueron aprobadas por el autor el 30-11 (D42 y D43), D53–D55 el 01-12 (fase P2) y E7 el 01-12 (D67). El formato del latido quedó fijado con D62. Implementadas en `server/lora_beacon/engine/motor.py`.

- **E1. Último contacto.** Cualquier paquete del dispositivo (latido, posición o telemetría) renueva el último contacto. Inf.
- **E2. Umbral de "sin reporte" (D42).** Si el latido sale cada T_latido = 60 s y se marca SIN REPORTE justo a los 60 s, el estado oscila con cualquier retraso de aire o de reintento. Por eso, umbral = K_latido × T_latido + T_gracia, con K_latido = 2 y T_gracia = 15 s (135 s en total), ambos en la tabla 4.1 y validados con la pérdida medida en T1.5 y T2.1. La edad del último contacto se ve en cada fila desde el primer segundo. SIS-CON-01 quedó reescrito así en la ERS viva. Un wearable asignado del que nunca llegó un paquete está SIN REPORTE desde el primer momento (D54). Inf.
- **E3. Prioridad del estado mostrado (D43, D126):** mayday > cancelado por bombero > inmóvil > apagado térmico > sin reporte > batería baja > OK. Las condiciones secundarias se muestran como insignias extra (por ejemplo, sin reporte + batería baja). Inf.
- **E4. Fin de la inmovilidad:** cuando un latido informe el estado local en movimiento o llegue una posición nueva a más de D_mov de la que tenía al empezar. Un latido con el estado local "inmóvil" la inicia como respaldo si se perdió el aviso (D55). El estado local "sin dato" (D62) no cambia nada. Formato fijado (D62); PV en banco.
- **E5. El mayday no se cierra solo.** Solo cambia por reconocer, por la cancelación del bombero o por el cierre con "Confirmado por". Ver. (D31)
- **E6. Apagado térmico y batería baja son condiciones:** el apagado térmico (D126) dura desde el aviso del nodo hasta su próximo paquete; la batería baja, mientras la última batería esté bajo B_baja. Desde D125 la temperatura no viaja por radio y la alerta térmica por U_term (D53) se retiró. Inf.
- **E7. Antigüedad de la última posición del mayday y la cancelación (D67):** hora de recepción − (hora de envío − hora del fix), con las dos horas del reloj del nodo; desconocida si falta una. Con hora conocida, reemplaza una posición más antigua; nunca termina una inmovilidad. Inf.

## 6. Estructura de carpetas

```
lora-beacon/
├── docs/                 # ERS, hitos, traspasos, este plan y el prompt del agente
├── config/               # parametros.toml (tabla 4.1) y config. de nodos (SIS-MNT-02)
├── server/               # Python: FastAPI, ingesta, motor, SQLite, exportación
│   ├── pyproject.toml
│   ├── lora_beacon/
│   │   ├── main.py       # arranque, sirve web/dist y la API
│   │   ├── config.py     # carga config/parametros.toml
│   │   ├── ingest/       # serial_meshtastic.py (P8), simulador.py, puerto_privado.py, procesador.py, modelo EventoRadio
│   │   ├── engine/       # motor de estados puro
│   │   ├── db/           # conexión, repositorios, migrations/0001_inicial.sql y 0002_despliegue_orden.sql
│   │   ├── api/          # REST + SSE (B4): rutas, difusión con seq, entidades y /api/demo
│   │   ├── export/       # sci211.py, sci204.py, registro_csv.py, despliegues_csv.py (P7)
│   │   └── geo/          # utm.py, distancia.py
│   └── tests/
├── web/                  # Svelte 5 + Vite + TS + Tailwind v4
│   ├── src/lib/{styles,components,screens,stores,api,map}/
│   ├── public/
│   ├── capacitor.config.ts   # app de la tablet (D40), creada en P5b
│   ├── android/          # proyecto Android que genera Capacitor (P5b)
│   └── tests/            # Playwright (sin desplazamiento, parpadeo, flujos)
├── maps/                 # .pmtiles (ignorados) + README de origen y licencia
├── scripts/              # mapas, escenarios de simulación, latencia
└── data/                 # BD y exportaciones (ignorado: datos personales)
```

No hay carpeta de firmware: llega con T1.1 y T1.6, que se trabajan en otro chat. Sí está `proto/lorabeacon.proto` (D62), el contrato de los mensajes propios que comparten el firmware y el servidor; no se edita sin una decisión nueva.

## 7. Contrato B4 propuesto (API)

Cada acción que cambia datos lleva el perfil en la cabecera `X-Perfil` (CI, ayudante general u operador de RF; sin contraseña, D14) y queda en la bitácora con hora y perfil (SIS-CON-09, SW-ASG-04).

| Método y ruta | Función |
|---|---|
| `GET /api/estado` | Foto completa: incidente, bomberos con estado, posición, UTM, edades y tiempo desplegado, cuadrillas, alarmas, nodos de infraestructura, clima, parámetros, `pantallas_secundarias` (D89) y `seq`. Implementada en P3 como entidades por clave, con horas en lugar de edades (sección 10) |
| `GET /api/eventos` (SSE) | Cambios en vivo con `id = <instancia>:<seq>`; con `Last-Event-ID` (o `?desde=`) reenvía lo pendiente o manda una foto nueva; `?pantalla=principal\|secundaria` registra el rol de pantalla y emite `event: pantallas` al variar `pantallas_secundarias` (D89); pulso cada `pulso_sse_s` (SIS-INT-04) |
| `GET /api/salud` | Enlace gateway–servidor: conectado, segundos desde el último paquete (SIS-INT-03) y `pantallas_secundarias` (D89) |
| `GET /api/version` | Versión del servidor y del contrato B4, para que la app de la tablet compruebe compatibilidad (D40) |
| mDNS `_lorabeacon._tcp` | Anuncio del servidor en la red local, con la dirección y el puerto (D40) |
| `POST /api/incidentes` · `PATCH /api/incidentes/{id}` · `POST /api/incidentes/{id}/cerrar` | Abrir (nombre, tipo, T_zona, modo sombra), cambiar T_zona y T_rastro (P5) y cerrar: no con maydays sin cerrar (D49); con cuadrillas desplegadas, aviso y confirmación (D59); la retención, SIS-DAT-01, en P7 |
| `POST /api/enlaces` · `POST /api/enlaces/{dispositivo}/desenlazar` · `POST /api/enlaces/{dispositivo}/cambiar` | Enlazar un dispositivo con un bombero (nombre libre) y avisar batería baja, sin reporte o sin clave; pasar un equipo ya enlazado a otro bombero exige `reasignar`. Desenlazar con motivo, aviso y confirmación, nunca con un mayday sin cerrar; cambiar de equipo conservando al bombero (D63) |
| `POST /api/cuadrillas` · `PATCH /api/cuadrillas/{id}` | Crear y cambiar miembros, líder o tarea, conservando el historial (SW-ASG-03) |
| `POST /api/cuadrillas/{id}/desplegar` · `POST /api/cuadrillas/{id}/replegar` · `PUT /api/cuadrillas/orden` | Inicio y fin del tiempo desplegado (D56), con `aviso_minimo` bajo N_mín_cuadrilla (D80), y orden de la lista (D57). `POST /api/cuadrillas` acepta `desplegar` para armar y desplegar en una acción (D82) |
| `POST /api/cuadrillas/{id}/disolver` | Disolver; si está desplegada, 409 con el aviso de D59 y `confirmar` (D84; agregada en P5) |
| `POST /api/alarmas/{id}/reconocer` · `POST /api/alarmas/{id}/cerrar` | Reconocer; cerrar con `confirmado_por` y texto obligatorio si es "otro" |
| `POST /api/nodos/{node_id}/identificar` | Identificar un nodo no identificado como un equipo registrado o uno nuevo (D47; agregada en P3) |
| `POST /api/nodos/{node_id}/ajeno` | Marcar o desmarcar un nodo no identificado como ajeno (D77, D83; agregada en P5) |
| `GET /api/bitacora` | Acciones con hora y perfil del incidente abierto o de `?incidente_id=` (D41; agregada en P3) |
| `PUT /api/clima` · `PUT /api/pm` · `PUT /api/infra/{id}/posicion` | Datos manuales |
| `GET /api/export/{sci211,sci204,registro,despliegues}.csv` | Exportación; despliegues: cuadrilla, integrantes, salida, regreso y tiempo total (D58) |
| `GET /api/incidentes/{id}/reproduccion` | Posiciones y estados por tiempo |
| `GET /api/mapas` · `GET /mapas/{zona}.{base,terreno}.pmtiles` | Zonas con mapa offline (límites, zooms, atribución) y sus archivos, servidos con peticiones Range (D39, D85; agregadas en P6) |
| `GET /api/rastros` | Recorrido de cada bombero durante T_rastro del incidente abierto, por bombero (SIS-UBI-03, D63; agregada en P6) |
| `POST /api/demo/*` | Solo con `--demo`: inyectar mayday, cancelación, inmovilidad, apagado térmico y encendido, nodo tardío y corte del gateway |

## 8. Fases

Una fase por sesión, en orden. Al cerrar cada una, verifica su criterio, marca su casilla y anota desviaciones en la sección 10.

- [x] **P0. Andamiaje.** (30-11-2026; ver la sección 10) `server/pyproject.toml` (uv) con FastAPI, uvicorn, aiosqlite, meshtastic y utm. `web/` con Svelte 5, Vite, TS, Tailwind v4 y `@fontsource/inter`. Tokens U2 copiados a `web/src/lib/styles/tokens.css`. FastAPI sirve `web/dist`. `config/parametros.toml` con la tabla 4.1. Scripts de arranque (`dev` y `start`). Prerrequisito: la laptop de desarrollo tiene Python 3.12.4, Node 22 y npm 10, pero no `uv` (al 30-11). Hay que instalarlo (`winget install astral-sh.uv` o `pip install uv`) y anotarlo en la sección 10.
  *Acepta:* con el WiFi apagado, la laptop abre la página, que carga sin errores de red (DevTools: 0 peticiones fuera de la red local); `pytest` y `npm run build` pasan.
- [x] **P1. Datos (B3).** (30-11-2026; ver la sección 10) `migrations/0001_inicial.sql` con las 12 tablas de B3 según D41 (registrada, incluidas `nodo_historial` y `bitacora`. El clima manual y las posiciones del PM y de la infraestructura quedan para una migración de P7. Repositorios. `evento` con `ts_tx`, `ts_rx`, RSSI, SNR y saltos (SIS-DAT-03).
  *Acepta:* una prueba crea la BD desde cero y desde la versión anterior (`user_version`) sin perder filas; la BD queda en `data/`.
- [x] **P2. Motor de estados + simulador (T1.3).** (01-12-2026; ver la sección 10) `EventoRadio` normalizado; simulador de 20 bomberos, 2 repetidores y el gateway con el escenario de la maqueta; motor puro con E1–E5. Agrega `k_latido = 2` y `t_gracia_s = 15` a `config/parametros.toml` (D42), con su validación en `config.py` y su prueba.
  *Acepta:* pruebas automáticas de todas las transiciones de SIS-CON-01, 02, 03, 06, 07, 10 y 11 con reloj inyectado (sin `sleep`).
- [x] **P3. API y tiempo real (B4).** (01-12-2026; ver la sección 10) REST, SSE con `seq`, `/api/salud` y bitácora con perfil. Migración `0002` con la tabla `despliegue` y la columna `cuadrilla.orden` (D56, D57), sus repositorios (incluida la lista de despliegues con sus integrantes, D58) y el tiempo desplegado del despliegue en curso con la alerta de T_zona en la foto; el simulador siembra los despliegues de la maqueta.
  *Acepta:* al detener la fuente, `/api/salud` y el SSE informan "sin enlace" en ≤ 5 s; al reanudar no falta ningún evento (SIS-INT-03). Un cliente que se reconecta con `Last-Event-ID` recibe lo pendiente.
- [x] **P4. Interfaz: lectura (T1.4).** (01-12-2026; ver la sección 10) Pantalla de perfil (desbloquea el audio), enlace previo y vista operativa con barra, banner, lista y mapa provisional con solo la grilla UTM (sin teselas). Modos claro y oscuro. Ajustes A1–A9, A19, A20 (parte del navegador), A24 y A29, más la parte de lectura de A25 (sección "No identificados" y banner "Equipo no identificado") y A26 (mayday sin incidente también en perfil y enlace previo). El enlace previo incluye sus acciones: abrir el incidente (nombre, tipo, T_zona y modo sombra) y enlazar wearables con sus avisos (SW-UI-07, A4, A22), porque es el camino obligatorio a la vista operativa. Alcance fijado por el autor el 01-12.
  *Acepta:* Playwright muestra los 20 bomberos del escenario sin desplazamiento a 1280 × 800 y a 1180 × 820 (SIS-UI-01); el parpadeo es ≤ 3 destellos/s (SW-UI-09); el beep suena en el primer mayday tras elegir el perfil y, después de recargar, aparece el chip "Activar sonido" y el beep suena tras tocarlo (D45); dos maydays simultáneos se ven como banners apilados en el orden de D44 y D65; el contador de mayday sigue D66; sin `--demo` se abre un incidente y se enlaza un wearable desde la interfaz; el aviso de modo sombra se ve en todas las pantallas operativas.
- [x] **P5. Interfaz: acciones.** (02-12-2026; ver la sección 10) Reconocer y cerrar mayday (D31), armar y editar cuadrillas (también desde el mapa), nodo sin enlazar (SW-ASG-05), desplegar, replegar y reordenar cuadrillas (D56, D57), cambio de T_zona y T_rastro, recarga directa a la operativa (SW-UI-08). Desenlazar ("Quitar", con motivo) y cambiar equipo (D63, D68), en el enlace previo y en la vista operativa (asignado por el autor el 01-12). Ajustes A10, A11, A18, A28 y lo que queda de A25 (protocolo aprobado, D77): "Identificar nodo", pista automática, marca "ajeno" y el aviso "No identificados" en la columna del mapa. Alto de la lista según D78: los avisos ("No identificados", "sin enlazar") y "Armar cuadrilla" van en la columna del mapa; el modal de selección usa filas de al menos 48 px. N_mín_cuadrilla = 5 en `config/parametros.toml` (D74); bajo el mínimo, aviso sin bloqueo (D80).
  *Acepta:* el flujo completo de la maqueta funciona contra el servidor en modo `--demo`; cada acción queda en la bitácora con hora y perfil. **El autor revisa la paridad visual con la maqueta → decide si se borra `artifacts/`.**
- [ ] **P5b. App de la tablet (D40).** *(Código completo y probado bajo Opción 1 el 03-12-2026: servidor con `zeroconf` y `GET /api/version`, interfaz web con QR en Vista RF, `plataforma.ts`, pantalla de conexión de tablet y bloqueo por versión, y proyecto Android Capacitor `web/android/` con plugin NSD/keep-awake/audio; pendiente solo compilar la `.apk` en una máquina con Android SDK + JDK 21 y la prueba física en tablet).* Capacitor en `web/` (`androidScheme: 'http'`, `cleartext: true`), CORS para `http://localhost` en FastAPI, anuncio mDNS con `zeroconf`, `GET /api/version`, búsqueda del servidor por NSD con respaldo por QR (el código se muestra en la vista RF de la laptop) y dirección manual, keep-awake, audio sin gesto (A20) y pantalla "Actualiza la app" si la versión no es compatible. Llave de firma fuera del repositorio. Guía de instalación manual en `web/README.md`. Prerrequisito: Android Studio con el SDK (`ANDROID_HOME` está vacío al 30-11) y un JDK compatible con la versión de Gradle que use Capacitor. La laptop tiene Java 26, que probablemente Gradle no admita todavía; lo usual es JDK 21 (PV: revisar la documentación de Capacitor y Gradle al instalar).
  *Acepta:* la APK, instalada a mano en una tablet Android con los datos móviles apagados y en un WiFi sin internet: encuentra la laptop sin escribir la dirección; muestra los 20 bomberos sin desplazamiento; la pantalla sigue encendida 30 min con la app abierta; el beep suena en el primer mayday sin tocar la pantalla (si no se logra, queda anotado y se usa el chip de A20); al apagar el servidor aparece "Sin conexión con el servidor" en ≤ 5 s y se recupera sola al volver; con una versión de API distinta muestra "Actualiza la app".
- [x] **P6. Mapa offline.** (02-12-2026; ver la sección 10) MapLibre + PMTiles servido con `Range`, estilos claro y oscuro, grilla UTM, marcadores por forma, rastros por T_rastro, repetidores con batería y alimentación, y el PM. Script en `scripts/` para generar el PMTiles de la zona de prueba. Fuente de datos topográficos con licencia que permita uso offline (PV: revisa la política de descarga de cada fuente antes de bajar teselas).
  *Acepta:* con la red apagada el mapa se ve; sin el archivo `.pmtiles` cae a la grilla UTM sin errores.
- [x] **P7. Vista RF, cierre y exportación.** Vista técnica (A16, A17, A23), clima manual (A15), cierre de incidente, SCI 211, SCI 204, registro completo y registro de despliegues (D58) en CSV (A12, A13), y reproducción (A21).
  *Acepta:* los cuatro CSV se abren en una planilla con acentos correctos (UTF-8 con BOM) y las coordenadas en UTM; la reproducción recorre el incidente simulado completo.
- [x] **P8a. Ingesta sin hardware (T1.2, D79).** (03-12-2026; ver la sección 10) Adaptador con `meshtastic` (serie y TCP): reconexión, `ts_rx` local, RSSI, SNR y saltos, e historial de `node_id` (D27). Decodificador del formato 1 (`proto/lorabeacon.proto`, puerto 300; D60–D62) en `ingest/puerto_privado.py`, probado con los vectores de `proto/vectores/`. Gateway virtual en `scripts/`: un proceso aparte que se presenta como un nodo Meshtastic por TCP y envía latidos y maydays de al menos 10 equipos, a una tasa realista para MediumFast. Con él, la interfaz muestra "DATOS SIMULADOS". Alta de equipos desde `config/nodos/inventario.csv` (D72). Va después de P7 y no espera T1.1. PV: el saludo de configuración que espera `TCPInterface` de la versión instalada.
  *Acepta:* los 20 vectores decodifican igual que en `formato1.json`; 10 equipos virtuales durante 30 min sin eventos perdidos; cortar y reanudar el gateway virtual no pierde eventos ya almacenados; los equipos del inventario aparecen registrados y uno que no está aparece como no identificado.
- [ ] **P8b. Ingesta real (T1.2).** El mismo adaptador con el gateway USB y nodos reales. **Requiere T1.1 terminada.**
  *Acepta:* 100 paquetes reales con RSSI y SNR en `evento` (criterio de T1.2); desconectar y reconectar el USB no pierde eventos ya almacenados.

- [x] **D90–D102 (sin fase hasta el 18-12-2026).** Multipantalla, pivote nacional (`.xlsx`), coexistencia de wearables, paleta, cola de maydays, interfaz dinámica, Formato 2, auth LAN y exportación anónima ya están en el código (`f8d7de6`). Se registran aquí como desviación de orden (sección 10, P9) y sus huecos se corrigen en P9a–P9d.

- [x] **P9a. Confiabilidad del procesador (D100, D104, D111, D112).** Prioridad 0: va antes que cualquier funcionalidad nueva.
  - C-001: el procesador captura errores por lote (registra, reintenta o reencola y sigue); la tarea queda supervisada y se reinicia sola. `/api/salud` y el SSE informan el estado del procesador, no solo el de la fuente.
  - D104: si el procesador está detenido, banner fijo "contabilidad detenida" en las pantallas, sin sonido.
  - C-007: la foto se lee dentro de una transacción de lectura; `componer()` tolera un bombero faltante.
  - C-005 / D111: `Confirmacion` ante cada copia de un mayday abierto; en cola si el gateway está caído.
  - C-006 / D112: un mayday dañado o sin id genera una notificación en la barra con el bombero de origen, sin alerta de mayday; el contador de descartes sale en `/api/salud`.
  - C-056: documentar o corregir el reordenamiento del lote (mayday primero) sin alterar el orden de inserción.
  *Acepta:* una prueba inyecta `OperationalError` y otra fuerza el intercalado de C-007: el procesador sigue, no se pierde ningún mayday y la salud muestra el evento; con el procesador detenido aparece el banner en ≤ 5 s; tres copias de un mayday abierto generan tres confirmaciones y una con el gateway caído queda en cola; un mayday con `mayday_id = 0` genera la notificación con el nombre del bombero.

- [x] **P9b. Datos personales y acceso LAN (D101, D106, D113, D115, D116, D117).**
  - C-004 / D106: la exportación anónima no lleva texto libre, seudonimiza ids anidados y escribe la llave fuera de la carpeta del paquete.
  - C-014 / D116: `purgar` borra también eventos y alarmas con `incidente_id` nulo anteriores al corte; se niega a correr con el servidor encendido.
  - C-019 / D117: el `.xlsx` real se carga desde `data/`; `config/` solo ejemplos.
  - D115: padrón de ejemplo con nombres ficticios en CSV, `.xlsx`, `cuerpo_xlsx.py` y pruebas. La reescritura del historial la hace Diego aparte, con respaldo previo.
  - C-016 / D113: con `--lan` el laptop también usa el token (cargado solo por la interfaz local); CORS limitado a localhost, `capacitor://localhost` y el `.local` propio.
  - C-015: el token no queda en el log de acceso.
  - C-017: `token_pm.local` siempre en `data/` (o ignorado donde esté), permisos `0600`.
  - C-021: importar el padrón queda en la bitácora con perfil y conteo.
  - C-022: los logs usan `bombero:<id>`, no nombres.
  - C-051: rotar el token va a la bitácora y cierra los SSE abiertos; `/mapas/` dentro de la guardia.
  *Acepta:* prueba con un nombre en un desenlace: no aparece en el paquete anónimo y la llave está en otra ruta; desde `127.0.0.1` con `--lan` y sin token, `POST /api/token-pm/rotar` responde 401; el log de acceso no contiene el token; `git grep` no encuentra apellidos del padrón de ejemplo en el árbol actual; `purgar` elimina un evento sin incidente anterior al corte.

- [x] **P9c. Interfaz y APK (D107, D119).**
  - C-012 / D107: marca de modo sombra en SCI 204, registro CSV y despliegues CSV (hoy solo SCI 211).
  - C-043 / D119: contadores siempre visibles; versión compacta bajo 1280 px.
  - C-040: importar y descargar el `.xlsx` pasan por `cliente.ts` y `urlConToken`; se revisa `r.ok`.
  - C-023: el tope de conexiones SSE desaloja la más antigua y nunca la Pantalla 1.
  - C-041: `@capacitor/cli` a 9.x; `npx cap sync android` sin errores. (Compilar la APK sigue siendo P5b.)
  - C-042: pruebas Playwright con `--lan` y cliente no local, audio en dos ventanas e incidente con modo sombra apagado.
  - C-058: la reproducción muestra "sin dato" en vez de OK para un bombero sin estado.
  - C-059: Playwright escribe en un directorio temporal, no en `data/`.
  *Acepta:* Playwright a 800×1280 muestra los cuatro contadores; las cuatro exportaciones llevan la marca cuando el incidente se abrió en modo sombra; la importación del `.xlsx` desde un cliente no local con token funciona y sin token da un error claro; la suite no deja carpetas `mapas-pw-*` en `data/`.

- [x] **P9d. Configuración, simulador y documentos (D98, D99, D114, D122, D123).**
  - C-027 / D123: simulador y gateway virtual en Formato 2 (batería en el Latido, bajada de `Confirmacion`); se retiran `t_tel_*` de `parametros.toml`.
  - C-028 / D114: `configurar_nodo.py` fuerza el modo normativo en repetidor y gateway y avisa en modo permisivo si EIRP > 27 dBm; un solo valor del límite.
  - C-026 / D122: recalcular `T_mín`, uso de canal y margen para ShortSlow (Anexo C); mismo valor, marcado provisorio, en `wearable.toml`, `parametros.toml` y la ERS Viva.
  - C-011: SOP de flasheo, `handoff-firmware.md`, `firmware-confiabilidad.md`, `plan-firmware.md`, `config/README.md` y `proto/README.md` según D98–D100 (ShortSlow, `CLIENT_MUTE`, Formato 2, `Confirmacion`).
  - C-020: `SECURITY.md`, documentación de privacidad y ayuda de la CLI según D101 y D106.
  - C-024: `docs/api/sse-eventos.md` regenerado desde el código (o con prueba de contrato).
  - C-025: pruebas independientes de la zona horaria y de estar en un repo git.
  - C-052, C-067: conteos (pruebas, rutas, vectores) y `CHANGELOG`/`README` con D94 en adelante.
  - C-045: limpiar en este plan las referencias a la ERS borrada del repo y a revisiones de la ERS de Claude.
  *Acepta:* `pytest` pasa con `TZ=UTC` fuera de un repo git; `--demo` muestra batería desde el Latido y el gateway virtual recibe la confirmación; el checklist del SOP aprueba un nodo configurado con el perfil versionado; `configurar_nodo.py --tx-power 22` en el repetidor se rechaza en modo normativo.

## 9. Decisiones y preguntas para el autor

1. ~~Aprobar el stack de la sección 2~~: aprobado el 30-11 como D39 y registrado en la ERS viva.
2. ~~¿Service worker o HTTPS local?~~: resuelto el 30-11 con D40 (app Android para la tablet, `localhost` para la laptop; sección 2.1). Registrado en la ERS viva. El aviso tablet–servidor (A24) pasó a requisito el 30-11 como SIS-INT-04.
3. ~~¿Umbral de E2?~~: aprobado el 30-11 como D42 (K_latido = 2, T_gracia = 15 s; SIS-CON-01 reescrito).
4. ~~¿Prioridad de estados E3?~~: aprobada el 30-11 como D43, sin cambios.
5. ~~¿Banners apilados para varios maydays (A6)?~~: aprobado el 30-11 como D44.
6. ~~¿Chip "Activar sonido" en la laptop (A20)?~~: aprobado el 30-11 como D45.
7. ~~¿Posición del PM y de los repetidores (A17)?~~: aprobado el 30-11 como D46. Se usa el GNSS del nodo si el firmware lo emite en modo infraestructura; si no, el operador de RF la marca a mano. El 01-12, D76 cambió el PM: se marca a mano, con la opción del GNSS del gateway, que el firmware debe emitir (H.1). Los repetidores siguen D46. El 02-12, D86 lo precisó: el PM aparece solo con el GNSS del gateway y se corrige con un diálogo al tocar su ícono; la corrección manda (P7).

Las decisiones D42–D46 están registradas en la ERS viva.

8. ~~Formato del latido y del campo "tiene la clave del gateway" (A22, E4)~~: fijado el 01-12 por el chat de firmware (D60–D62). P8 espera ahora los vectores de prueba.
9. ~~Alta de equipos sin `--demo` (para P8)~~: resuelto el 01-12 con D79. El servidor importa `config/nodos/inventario.csv` (D72) en P8a; al identificar un nodo, se registra con "Identificar nodo" (D77). Las pruebas de P4 siguen sembrando con `scripts/sembrar_equipos.py`.
10. ~~¿Capa satelital en el mapa?~~: aprobada el 02-12 como D87 e implementada como complemento de P6 (sección 10, P6, "Después del cierre").
11. **PM sin GNSS del gateway (D86, se completa en P7):** el gateway tiene GNSS y que no lo tenga es extraordinario. Respuesta preliminar del autor (02-12): se corrige seleccionando el PM, con un botón de interacción en el diálogo existente. El detalle se cierra en P7.

Siguen pendientes de la reunión con el GTO: zona UTM y dígitos, T_zona por defecto, mínimo de integrantes por cuadrilla, formato SCI 211/204, la estación meteorológica y el router o hotspot del PM.

## 10. Desviaciones y hallazgos

(El agente anota aquí, por fase, lo que se desvió del plan y por qué.)

### P0. Andamiaje (30-11-2026)

**Criterio de aceptación.**
- `uv run pytest` en `server/`: 12 pasan (carga de la tabla 4.1, carga estricta y FastAPI sirviendo `web/dist`). Ver.
- `npm run check` (svelte-check con `--fail-on-warnings`): 0 errores, 0 advertencias. `npm run build`: pasa. Ver.
- `npm run test:e2e` (Playwright contra FastAPI sirviendo `dist/`): 2 pasan. La prueba `test_sis_int_01_sin_peticiones_fuera_del_origen_local` corta toda petición fuera del origen local y comprueba 0 peticiones externas, 0 fallidas, 0 errores de consola e Inter cargada desde `/assets`. La otra comprueba el cambio de tokens entre los modos claro y oscuro. Ver.
- `scripts/start.ps1` y `scripts/dev.ps1` corridos de verdad: la página, el favicon, el JS y el CSS responden 200 desde `127.0.0.1:8000`, y en desarrollo el proxy `/api` de Vite llega al servidor. Ver.
- **Pendiente del autor:** la prueba literal "con el WiFi apagado y DevTools abierto". La prueba automática la simula cortando las peticiones externas, pero no apaga la tarjeta de red.
- En `dist/` solo aparecen como URL absolutas los espacios de nombres XML (`w3.org`) y los enlaces que Svelte pone en el texto de sus mensajes de error (`svelte.dev/e/…`). Ninguno genera peticiones. Ver.

**Entorno.**
- `uv` 0.13.10 instalado con `winget install astral-sh.uv` el 30-11. Requiere abrir una terminal nueva para que quede en el PATH. Ver.
- Versiones resueltas: FastAPI 0.165, uvicorn 0.55, aiosqlite 0.22.1, meshtastic 2.7.11, utm 0.9.0; Svelte 5.59, Vite 8.4, Tailwind 4.3.5, TypeScript 6.0.3, @fontsource/inter 5.3, Playwright 1.65 (Chromium 159). Ver.

**Desviaciones y decisiones menores.**
- **TypeScript fijado en ^6.** npm instaló TypeScript 7, pero svelte-check 4.7.9 exige 5 o 6 como dependencia par. Se revisa cuando svelte-check soporte TypeScript 7. Ver.
- **`httpx2` en lugar de `httpx`** como dependencia de desarrollo. El TestClient de FastAPI necesita un cliente HTTP, y Starlette 1.10 marca `httpx` como obsoleto y pide `httpx2`. Es solo para pruebas y no viaja en operación. Ver.
- **Playwright** como dependencia de desarrollo. Ya estaba previsto en las secciones 5 y 6 del plan y se adelantó a P0 para verificar que no salen peticiones externas. El navegador de pruebas se descarga de internet una sola vez (`npx playwright install chromium`), solo en la máquina de desarrollo. Ver.
- **`meshtastic>=2.7,<2.8`.** Se resolvió la 2.7.11. Es la versión de la librería de Python, que se publica aparte del firmware 2.7.26 (D21). La compatibilidad con el firmware se comprueba en P8. Inf.
- **meshtastic trae `bleak` y `winrt-*`** (Bluetooth) como dependencias transitivas. No se usan (la conexión es USB serie), pero vienen con el paquete. Inf.
- **Subconjunto de la fuente:** solo `latin` de Inter, en los pesos 400, 500, 600 y 700. Cubre el español (Latin-1). Los signos fuera del subconjunto, como "≤", se dibujan con la fuente del sistema. Inf.
- **`data-theme` en `<html>`, no en `<body>`** (la maqueta lo pone en el body). Así el modo oscuro también cubre el fondo del documento y los controles nativos (`color-scheme: dark`). Los tokens no cambian. Inf.
- **Tokens en Tailwind con `@theme inline`** y nombres cortos tomados de las clases de la maqueta (`bg-lienzo`, `text-primario`, `border-suave`, `bg-mayday`, `bg-institucional`…). Sin `inline`, el modo oscuro no se aplicaría a las utilidades. La paleta por defecto de Tailwind sigue activa, porque la maqueta usa `bg-black/60`, `accent-blue-600`, `text-amber-600` y `bg-gray-400`. Se mapean a tokens en P4. Inf.
- **`[geo]` en `parametros.toml`:** zona 19, hemisferio S, marcado PROVISORIO. Es la zona de la maqueta (19H). La zona y los dígitos se validan con el GTO (D36, H.1), y los dígitos no se fijaron. PV.
- **`[servidor]` en `parametros.toml`** (host `127.0.0.1`, puerto 8000). No es de la tabla 4.1. Escucha solo en localhost hasta P5b, cuando la tablet necesite `0.0.0.0` con CORS y mDNS. El proxy de Vite lee ese mismo puerto. Inf.
- **Sin valor de T_zona** en `parametros.toml`: la tabla 4.1 dice que lo fija el CI en cada incidente. Tampoco se agregaron K ni T_gracia (E2), que esperan la pregunta 3 de la sección 9. Ver.
- **Página de P0:** muestra los tokens con un botón de cambio de tema. Las pantallas reales llegan en P4.
- **Scripts solo en PowerShell** (`scripts/dev.ps1` y `scripts/start.ps1`), con BOM UTF-8 para que PowerShell 5.1 lea bien los acentos. Si se necesitan en macOS o Linux, se agregan versiones `.sh`. Inf.
- `uv run lora-beacon --recargar` usa la fábrica `lora_beacon.main:fabrica`, porque uvicorn necesita importar la app por nombre para recargar. Ver.

### P1. Datos (30-11-2026)

**Criterio de aceptación.**
- `uv run pytest` en `server/`: 68 pasan (las 12 de P0 y 56 nuevas, contando las de D47–D50 del 01-12). Ver.
- **Desde cero:** `test_sw_dat_02_bd_desde_cero_crea_las_12_tablas_de_b3` comprueba las 12 tablas, sus columnas según B3 y `user_version = 1`. Ver.
- **Desde la versión anterior:** como solo existe la 0001, se prueba de dos formas. (a) `test_sw_dat_02_migra_desde_la_version_anterior_sin_perder_filas`: una 0002 simulada (agrega una columna y una tabla) sobre una BD con filas en las 12 tablas; quedan las mismas filas, sin cambios, y `user_version = 2`. (b) `test_sw_dat_02_migraciones_reales_desde_la_version_1_sin_perder_filas` toma una BD poblada en la versión 1 y la lleva a la última: hoy no hace nada, pero cubrirá sin cambios la migración de P7. Además, una migración que falla se deshace entera y una BD más nueva que el código no se abre. Ver.
- **La BD queda en `data/`:** `uv run lora-beacon` creó `data/lora_beacon.db` al arrancar (WAL, `user_version = 1`, 12 tablas). Después de matar el proceso a la fuerza, `integrity_check` dio `ok`. `git status` no la muestra, y `test_bd_queda_en_data_ignorada_por_git` comprueba que la BD y sus archivos `-wal` y `-shm` estén ignorados. Ver.
- La interfaz no cambió en esta fase: no se corrieron `npm run build` ni Playwright.

**Diseño y decisiones menores.**
- **Un escritor y un lector.** Toda escritura pasa por `async with bd.escribir() as tx:`, con un candado de asyncio y `BEGIN IMMEDIATE`: dos corrutinas nunca mezclan sentencias en una transacción. Las lecturas van por otra conexión con `query_only`, que en WAL solo ve lo confirmado. Una violación del esquema (CHECK, UNIQUE, FK o trigger) llega como `ErrorDatos` y deshace la transacción entera. Inf.
- **Horas:** texto ISO 8601 en la hora local del servidor, con milisegundos y desfase (`2026-11-30T11:20:00.000-03:00`). El desfase evita la ambigüedad al cambiar el horario de verano de Chile; por eso el orden se toma del `id` y no del texto. Los repositorios reciben la hora como argumento (reloj inyectado) y rechazan una hora sin zona. Inf.
- **`synchronous` en FULL** (el valor por defecto), no NORMAL: con WAL y NORMAL, un corte de luz puede perder las últimas transacciones confirmadas. Ver. (documentación de SQLite)
- **Ids propios** (`id INTEGER PRIMARY KEY`) en `nodo_historial`, `asignacion`, `acceso`, `miembro_cuadrilla` y `tarea`, que B3 lista sin clave. La API los necesita para nombrar una fila (cerrar una asignación, PATCH). Inf.
- **`node_id` como INTEGER**: el número de nodo de Meshtastic (uint32), no el texto `!xxxxxxxx`. Inf.
- **Códigos en ASCII:** perfiles `ci`, `ayudante_general` y `operador_rf` (van en la cabecera `X-Perfil`, que solo admite ASCII) y `companero` en `confirmado_por`. La interfaz muestra las etiquetas con acentos. Inf.
- **Reglas en el esquema** (tablas STRICT): no se cierra una alarma sin `confirmado_por`, "otro" exige texto y ninguna hora queda sin su perfil o equipo (D31); un trigger impide cambiar `modo_sombra` (A3); a lo más un incidente abierto (A4); una asignación abierta por dispositivo en cada incidente (D41); un bombero en una sola cuadrilla vigente (SW-ASG-03); un node_id vigente por equipo y por número (D27); no se cierra un incidente con maydays sin cerrar (D49). Triggers impiden modificar `evento` y `bitacora`, que solo admiten inserciones; la única excepción es completar una sola vez el equipo de un evento de un nodo no identificado (D47). La retención (SIS-DAT-01, P7) podrá borrar. Inf.
- **Bitácora en la misma transacción.** Los repositorios de acciones de un operador exigen el perfil y escriben su entrada en la misma transacción que el cambio: abrir, cerrar y cambiar T_zona o T_rastro del incidente; asignar y cerrar asignaciones; crear y disolver cuadrillas; integrantes, líder y tarea; reconocer y cerrar alarmas; identificar un nodo (D47). Lo que llega por radio (evento, alarma nueva, cancelación del bombero, node_id) no va a la bitácora: queda en `evento` y `alarma`. Inf.
- **Cerrar el incidente** cierra sus asignaciones, pertenencias y cuadrillas abiertas a la hora de cierre. Se rechaza si queda algún mayday sin cerrar (D49). Inf.
- **Evento y alarma por node_id** (D47): la ingesta entrega el node_id de origen y el repositorio busca el equipo dentro de la misma transacción, así que nunca guarda un equipo que no coincida con el node_id. Al identificar un nodo, su historial de node_id empieza con su primer paquete. Inf.
- **Cuadrillas:** el líder debe ser integrante. Si sale, la cuadrilla queda sin líder (y queda en la bitácora). El mínimo de integrantes (SW-ASG-05) no se impone porque es PV con el GTO.
- **`t_rastro`:** la BD solo exige que no esté vacío. La API (P3) lo valida contra `[incidente].t_rastro_opciones`, para no fijar parámetros en el esquema.
- **`acceso` (V2)** queda con las columnas de B3 y sin repositorio.
- **`RUTA_BD`** es una constante de `config.py` (`data/lora_beacon.db`), igual que `RUTA_WEB_DIST`, y no va en `parametros.toml` porque no es de la tabla 4.1. `--bd` permite otra ruta. El servidor abre y migra la BD al arrancar y la cierra al detenerse.
- **Sin dependencias nuevas.** Las pruebas asíncronas usan el plugin de pytest que trae anyio, que ya viene con FastAPI. No se agregó pytest-asyncio. Ver.

**Hallazgos y preguntas abiertas.** Las preguntas 1 a 4 las respondió el autor el 01-12 (D47–D50, registradas en el Anexo F; desde el 17-12, base Decisiones de Notion). Se implementaron corrigiendo la 0001, que aún no tenía commit, en lugar de agregar una 0002.
1. ~~Paquete de un nodo que no está en `dispositivo`~~: resuelto con D47. Se guarda con su node_id y sin equipo, sus alertas llegan a la interfaz y el CI lo identifica (`personal.identificar_nodo`). El protocolo está en propuesta en `docs/protocolo-nodo-no-identificado.md` (ajuste A25 para P4 y P5). Cambia B3: `node_id` en `evento` y `alarma`, y `dispositivo_id` opcional en ambas.
2. ~~Mayday sin incidente abierto~~: resuelto con D48. Se acepta y se gestiona igual (`alarma.incidente_id` opcional; ajuste A26).
3. ~~Id del mayday~~: resuelto el 01-12 con D50. Es un id aleatorio de 32 bits por activación, que se repite en las copias y en la cancelación. La alarma lleva `mayday_id`, con (`node_id`, `mayday_id`) única. Las cuatro reglas viven en `alarmas.registrar_mayday` y `alarmas.registrar_cancelacion` (pruebas `test_d50_*`). El chat de firmware recibe el formato en `docs/handoff-firmware.md`. El formato binario del payload sigue pendiente con el puerto privado (H.1) y bloquea P8.
4. ~~¿Se puede cerrar un incidente con un mayday abierto?~~: resuelto con D49. No se puede mientras quede un mayday sin cerrar, sea activo, reconocido, cancelado por el bombero o sin incidente ("activos" = "sin cerrar", confirmado por el autor el 01-12). Lo impiden el repositorio y un trigger (ajuste A27).
5. **`acceso` no tiene `incidente_id` en B3.** Probablemente lo necesite en V2. No afecta a V1.
6. **Batería con alimentación externa.** Meshtastic informaría `battery_level = 101` cuando hay alimentación externa. `bat_pct` solo exige ≥ 0 y la interpretación queda para el motor (P2). PV: confirmarlo en la documentación de DeviceMetrics.
   **Error en la ERS (01-12):** B2 pone la temperatura en DeviceMetrics, pero ese mensaje solo trae `battery_level`, `voltage`, `channel_utilization`, `air_util_tx` y `uptime_seconds`; la temperatura está en `EnvironmentMetrics` (Ver. en los protobuf de `meshtastic` 2.7.11). El transporte lo decide el chat de firmware (`docs/handoff-firmware.md`, sección 9). La tabla `evento` ya tiene `temp_c`, así que el esquema no cambia.
   **D51 y D52 (01-12):** contrato de los mensajes propios (`.proto` con versión, posición en la cancelación, mayday activo en el latido, hora 0 = sin hora) y mayday que sobrevive a un reinicio. Para el motor de P2, un latido con un mayday activo cuyo id el servidor no conoce crea su alarma con la regla 1 de D50 (confirmado por el autor el 01-12).
7. **Para P2:** el escenario del simulador debería incluir un nodo no identificado, un mayday sin incidente abierto, copias repetidas de un mayday y una cancelación que llega antes que su mayday, para probar D47, D48 y D50 de punta a punta. Inf.
8. **Para la BD local:** la 0001 cambió antes del primer commit. Una `data/lora_beacon.db` creada antes del 01-12 tiene el esquema viejo con la misma versión, así que hay que borrarla (estaba vacía). Desde el commit, una migración publicada nunca se edita.

### P2. Motor de estados y simulador (01-12-2026)

**Criterio de aceptación.**
- `uv run pytest` en `server/`: 177 pasan (las 68 de P1 y 109 nuevas). Ninguna usa `sleep`: el motor recibe la hora como argumento y el procesador, un reloj falso que la prueba adelanta. Ver.
- Transiciones probadas, con el requisito en el nombre de cada prueba (`test_motor.py` para el motor puro y `test_procesador.py` de punta a punta: cola → `evento` → alarmas → motor → foto). Ver.

| Requisito | Qué se prueba | Pruebas |
|---|---|---|
| SIS-CON-01 (D42, D54) | OK a los 134,999 s y SIN REPORTE a los 135 s; el umbral sale de los parámetros; edad del contacto desde el primer segundo; cualquiera de los 7 tipos de paquete renueva el contacto (E1); vuelve a OK al reportar; sin ningún paquete, SIN REPORTE de inmediato; con la evaluación periódica de 1 s, la transición se avisa justo a los 135 s | 16 |
| SIS-CON-02 | Alarma con nombre, cuadrilla, última posición y estado "activa", en la misma evaluación que recibe el paquete; el bombero pasa a MAYDAY | 2 (más el escenario) |
| SIS-CON-03 (E4, D55) | Aviso de inmovilidad; termina con un latido en movimiento o una posición a más de D_mov; no termina con un latido "quieto", una posición a menos de D_mov ni la posición del mayday; el latido "inmóvil" la inicia como respaldo | 9 |
| SIS-CON-06 (D53) | Alerta sobre U_term, no en U_term; desde la alerta o la telemetría; termina con una lectura posterior normal | 4 (más 2) |
| SIS-CON-07 | Bajo B_baja, no en B_baja; se recupera; 101 es alimentación externa; aviso antes del despliegue (equipo sin enlazar) y durante el incidente | 5 |
| SIS-CON-10 | "Cancelado por bombero" sin retirar la alarma, con hora y equipo; también después de reconocerla | 4 |
| SIS-CON-11 | Cierre desde activa, reconocida o cancelada, solo con "Confirmado por"; reconocer no cierra; una copia atrasada no reabre (D50) | 10 |

- También: prioridad e insignias de D43 en todas las combinaciones, D47 (nodo no identificado con mayday, que deja de serlo al identificarlo), D48 (mayday sin incidente), las cuatro reglas de D50 de punta a punta y D51 (un latido con un mayday desconocido lo crea). Ver.
- **La aplicación corrida de verdad:** `uv run lora-beacon --demo` sembró el escenario (6.822 paquetes de historia, generados y procesados en ~0,3 s), registró en la consola la foto de la maqueta (J. Soto en mayday, V. Morales inmóvil, N. Silva sin reporte, C. Vera con batería baja, los 16 restantes OK y la infraestructura OK) y sirvió la página (200). La BD quedó en `data/demo.db`, ignorada por git. Ver.
- La interfaz no cambió en esta fase: no se corrieron `npm run build` ni Playwright.

**Diseño y decisiones menores.**
- **Motor puro** (`engine/motor.py`): `aplicar(nodo, evento)` acumula lo que se sabe de cada node_id (contacto, posición, batería, temperatura, inmovilidad, último latido, RSSI, SNR y uso del canal) y `calcular(nodo, alarmas, p, ahora)` da el estado mostrado, las insignias y las edades. El mayday sale de las alarmas de la BD, donde P1 ya aplica D50: el motor no duplica esas reglas. Inf.
- **Foto** (`engine/foto.py`, también pura): bomberos por cuadrilla con el líder primero, alarmas con nombre, cuadrilla y posición, equipos sin enlazar, nodos no identificados e infraestructura. Es lo que P3 serializa en `GET /api/estado`. `transiciones()` compara dos fotos sin contar el paso de las edades, para que P3 difunda solo los cambios. Inf.
- **Procesador** (`ingest/procesador.py`): guarda cada lote en una transacción, aplica D50 y D51, actualiza el motor y compone la foto. Sin paquetes, vuelve a evaluar cada `[servidor].periodo_evaluacion_s` (SIS-CON-01). Al arrancar reconstruye el motor con los eventos posteriores al último incidente cerrado. Si la BD rechaza un lote, lo reintenta evento por evento y solo descarta el que falla, con un error en el registro (SIS-INT-03). Las acciones de los operadores (P3) llaman a `refrescar()`. Inf.
- **Horas del motor:** el contacto, la posición y la inmovilidad usan `ts_rx` (reloj del servidor), nunca la hora del nodo. Sin internet, el reloj de la laptop puede no coincidir con la hora GNSS, y mezclar los dos daría edades negativas o falsas. La temperatura y la batería que mandan son las del último paquete en llegar. Inf.
- **Posición del mayday y de la cancelación:** B2 la llama "última posición conocida" y no trae la hora del fix. Se usa solo si no hay otra posición del equipo, con antigüedad desconocida; nunca reemplaza una posición más reciente ni termina una inmovilidad. Pendiente nuevo en H.1. Inf.
- **`battery_level = 101`** se trata como alimentación externa (no es batería baja) y se informa aparte. PV: confirmar en el firmware 2.7.26 (H.1).
- **`EventoRadio`** (`ingest/modelo.py`) valida lo mínimo al crearse (node_id y mayday_id de 32 bits, horas con zona, lat y lon juntas, mayday_id en el mayday y la cancelación, temperatura en la alerta térmica). Los campos sin columna en `evento` van en `extra` con el nombre de Meshtastic (`channel_utilization`, `air_util_tx`, `voltage`) o del latido provisorio (`mayday_id`, `modo`, `estado_local`, `contador`, `tiene_clave_gw`), y `desde_evento` hace la vuelta.
- **`ingest/puerto_privado.py`**, marcado PROVISORIO, solo tiene los valores del latido (modo y estado local). El decodificador llega con el `.proto` del firmware (P8): hoy no hay payloads que decodificar, porque el simulador entrega `EventoRadio` ya armados.
- **Simulador** (`ingest/simulador.py` con los datos de `ingest/escenario_maqueta.py`): 20 bomberos, 2 repetidores y el gateway con los nombres ficticios, las UTM 19H y las situaciones de la maqueta. Genera toda la historia desde la apertura (3 h 12) con los tiempos de la tabla 4.1: latido cada T_latido, telemetría cada T_tel, posición según SIS-UBI-01 e inmovilidad tras T_inmóvil. Cada mayday llega dos veces (directo y difusión de respaldo, D28) y los latidos siguientes repiten su id (D51). Es determinista: la misma semilla y la misma t0 dan los mismos paquetes. Inyecciones para `/api/demo/*` (P3): mayday, cancelación, inmóvil y "se mueve", térmica y "se enfría", nodo tardío sin enlazar (LB-21, batería 14 %), nodo no identificado (`!0badcafe`) con mayday, cancelación antes que su mayday y corte del gateway.
- **Temperatura en el simulador:** va en la telemetría, como si fuera `EnvironmentMetrics`. Provisorio hasta que el firmware decida el transporte (sección 9 del traspaso al firmware).
- **Modo demo** (`uv run lora-beacon --demo`): usa `data/demo.db`, que se borra y se vuelve a crear en cada arranque; no se combina con `--bd`, para no borrar nunca otra BD. Con `--recargar` pasa por la variable de entorno `LORA_BEACON_DEMO`. Las rutas `/api/demo/*` y la etiqueta "DATOS SIMULADOS" llegan con P3 y P4. Sin `--demo` el procesador corre igual, sin fuente: el adaptador serie llega en P8.
- **Parámetros:** `k_latido = 2` y `t_gracia_s = 15` en `[estados]` (D42), validados (`k_latido ≥ 1`, `t_gracia_s ≥ 0`, `t_latido_s > 0`). **Nuevo, fuera de la tabla 4.1:** `[servidor].periodo_evaluacion_s = 1`, cada cuánto el motor reevalúa sin paquetes; `config.py` exige 1–5 s por SIS-CON-01. Ver.
- **Repositorios:** se agregaron lecturas (`personal.bomberos`, `personal.dispositivos`, `personal.node_ids_registrados` y `eventos.desde_ultimo_cierre`) y `eventos.guardar_lote`, que inserta un lote en una sola sentencia y busca el equipo por node_id dentro de ella (D47). Con un `guardar` por evento, la suite tardaba 28 s; con el lote, 11–14 s, y la historia del demo se procesa en ~0,2 s. Una prueba compara sus filas con las de `guardar`. Sin cambios en el esquema.
- **Un node_id antiguo de un equipo registrado no es "no identificado":** la foto compara contra todo `nodo_historial`, no solo contra el node_id vigente. Ver. (prueba)
- **Consola:** el servidor registra cada transición (`14:32:05 N. Silva (LB-12): ok -> sin_reporte`), con la flecha en ASCII porque la consola de Windows redirigida no siempre está en UTF-8. La consola no se guarda en disco.
- **Sin dependencias nuevas.** El simulador usa `utm` (ya estaba) para pasar las UTM de la maqueta a lat/lon. La distancia de E4 es un haversine propio (`geo/distancia.py`). Ver.

**Hallazgos y preguntas abiertas.**
1. ~~Fin de la alerta térmica, SIN REPORTE de un wearable que nunca reportó e inmovilidad por el latido~~: resueltas por el autor el 01-12 como D53, D54 y D55, registradas en el Anexo F (desde el 17-12, base Decisiones de Notion).
2. **D53 necesita la temperatura de forma periódica.** Si el firmware solo la envía con la alerta térmica (opción c de la sección 9 del traspaso al firmware), la alerta nunca se apaga. Pendiente nuevo en H.1 y en el traspaso al firmware. Inf.
3. **Hora del fix de la "última posición conocida"** del mayday y de la cancelación: sin ella, su antigüedad es desconocida. Pendiente nuevo en H.1 y pregunta al firmware. Inf.
4. ~~¿Desde cuándo se cuenta el tiempo desplegado (SIS-CON-05, A9)?~~: resuelto por el autor el 01-12 como D56. Empieza cuando el CI despliega la cuadrilla en el software y termina cuando la repliega; quien se suma a una cuadrilla desplegada cuenta desde que entra. Cambia B3 (tabla `despliegue`), con migración en P3. El autor resolvió el mismo día que cada despliegue parte de cero y queda registrado con cuadrilla, integrantes, salida, regreso y tiempo total (D58; CSV de despliegues en P7).
5. ~~Orden de las cuadrillas en la lista~~: resuelto por el autor el 01-12 como D57. El CI las reordena; una cuadrilla nueva queda al final (columna `cuadrilla.orden`, migración en P3; la acción en la interfaz, en P5). Hasta entonces, `cuadrillas.vigentes` sigue ordenando por creación.
6. **Mayday sin incidente de un equipo registrado** (D48): la foto lo muestra con su etiqueta y sin nombre, porque fuera de un incidente no hay asignación. Inf.
7. **Requisitos con la parte del servidor implementada:** SW-CON-03; SIS-CON-01, 03, 06 y 07 (detección y estado); SIS-CON-02, 10 y 11 (alarma y su ciclo en el servidor; la interfaz llega en P4 y P5). El autor decide si pasan a "Implementado".

### P3. API y tiempo real (01-12-2026)

**Criterio de aceptación.**
- `uv run pytest` en `server/`: 230 pasan (las 177 de P2 y 53 nuevas), tres corridas seguidas sin fallas; 242 tras D63 (abajo). Nuevas: `test_despliegue.py` (17), `test_difusion.py` (9), `test_api.py` (23), `test_sse_e2e.py` (1) y 3 de configuración. Ver.
- **"Sin enlace" en ≤ 5 s (SIS-INT-03).** (a) `test_sse_e2e.py` levanta uvicorn de verdad en modo demo, conecta un cliente SSE real, corta el gateway (`POST /api/demo/gateway/cortar`) y comprueba que el cambio de `salud` llega por SSE y que `/api/salud` dice `conectado: false`, ambos en ≤ 5 s. (b) Con reloj falso (`test_difusion.py`), el corte se publica en la evaluación siguiente: 1 s (`periodo_evaluacion_s`). (c) Corrida a mano con `curl`: el pulso informó el corte a los 0,5 s y el cambio con seq llegó a los 0,7 s. Ver.
- **Al reanudar no falta ningún evento.** Lo almacenado antes del corte sigue intacto, la ingesta se reanuda al reconectar y un cliente que se desconectó antes del corte recibe, al volver con `Last-Event-ID`, todos los mensajes con el seq sin huecos: el corte, la reconexión y el reconocimiento del mayday que hizo un operador mientras estaba fuera (`test_sis_int_03_…` y `test_p3_acepta_…`). Ver.
- **`Last-Event-ID`.** Reenvía lo pendiente en orden y sin duplicados; con otra instancia (servidor reiniciado), un seq que no existe o el historial agotado, manda la foto completa. Probado con `curl` y con un `EventSource` de Chromium (Playwright): recibió `foto`, `cambios` y `pulso`, con 0 peticiones fuera del origen local. Ver.
- **La aplicación corrida de verdad:** `uv run lora-beacon --demo` sirvió la foto de la maqueta por `/api/estado` (20 bomberos, 4 cuadrillas, J. Soto en mayday con su UTM 19H, C3 con "Rotar") y el SSE. `npx playwright test` en `web/` (compila la interfaz y arranca el servidor sin `--demo`): 2 pasan. Ese arranque llevó `data/lora_beacon.db` (vacía) de la versión 1 a la 2. Ver.
- La interfaz no cambió en esta fase: no se corrió `svelte-check`; `npm run build` sí corrió, dentro de Playwright.

**Diseño y decisiones menores.**
- **Foto como entidades por clave** (`api/entidades.py`): `incidente`, `salud`, `bombero:<id>` (sin el equipo, para que la fila no cambie de identidad al cambiar de equipo, D63), `cuadrilla:<id>`, `alarma:<id>`, `sin_enlazar:<equipo>`, `no_identificado:<node_id>` e `infra:<equipo>`. El SSE manda solo las que cambian (`upsert`) y las que desaparecen (`quitar`). Inf.
- **Horas en lugar de edades** (desviación de la sección 7, que decía "edades"). Si las entidades llevaran edades, cambiarían cada segundo y el SSE reenviaría todo. Llevan el último contacto, la hora de la posición y la del despliegue, y cada mensaje trae `ahora`, la hora del servidor: la interfaz (P4) calcula la antigüedad contra esa hora, así que no depende de que el reloj de la tablet coincida con el de la laptop. Los cambios de estado (SIN REPORTE, alerta de T_zona) los decide el servidor y llegan como cambio de la entidad. Una prueba comprueba que 20 s sin paquetes ni umbrales no generan mensajes. Inf.
- **`id: <instancia>:<seq>`** (desviación: la sección 7 decía `id = seq`). La instancia es un id al azar por arranque: tras un reinicio el seq vuelve a 1, y sin la instancia un cliente podría tomar un seq viejo por uno nuevo y perder cambios. `GET /api/estado` entrega `seq` e `instancia`. Inf.
- **Historial y clientes lentos:** se guardan los últimos 2000 mensajes (en el demo, varios minutos) y cada cliente tiene una cola de 500. Un cliente que no lee a tiempo se desconecta y, al volver, recibe lo pendiente o la foto: nunca se pierde un cambio en silencio. `retry: 1000` para que el navegador reintente al segundo. Son constantes de `api/difusion.py`, no parámetros del sistema. Inf.
- **Pulso del SSE:** cada `[servidor].pulso_sse_s = 2` (nuevo, fuera de la tabla 4.1; `config.py` exige 1–2 s), con la hora del servidor, el último seq y la salud del enlace. Es lo que permite a la interfaz cumplir SIS-INT-04 (avisar en ≤ 5 s que perdió el servidor) aunque la red caiga sin cerrar la conexión. Inf.
- **Enlace gateway–servidor** (`MonitorEnlace`): conectado si la fuente informa `conectada` y su tarea sigue viva. Sin `--demo` no hay fuente hasta P8, y `salud` dice `fuente: null, conectado: false`. Inf.
- **Errores** con `{"detail": {"codigo", "mensaje"}}`: 400 sin `X-Perfil` o con un perfil desconocido, 404 si no existe, 409 si viola una regla (D31, D49, D59…) y 422 si el cuerpo no es válido. Una prueba recorre las 13 acciones y comprueba que ninguna cambia datos sin perfil. Inf.
- **Rutas agregadas al contrato** (sección 7 actualizada): `PATCH /api/incidentes/{id}` (T_zona y T_rastro, que P5 necesita y el repositorio ya tenía), `POST /api/nodos/{node_id}/identificar` (D47; acepta `!0badcafe` o el número) y `GET /api/bitacora`. Las rutas `/api/demo/*` (A18) inyectan mayday, cancelación, cancelación antes que su mayday, inmovilidad y fin, térmica y fin, nodo tardío, nodo no identificado con su mayday, y corte y reconexión del gateway; no llevan perfil porque simulan la radio, no a un operador. No se adelantaron `/api/version`, CORS ni mDNS (P5b), ni la exportación y la retención (P7).
- **Validaciones de la API:** solo se enlazan wearables; pasar un equipo ya enlazado a otro bombero exige `reasignar: true` (antes, el repositorio cerraba la asignación anterior sin avisar), y esa comprobación va dentro de la transacción; una cuadrilla solo se arma con bomberos enlazados en el incidente abierto. El enlace no se impide por batería baja, sin reporte o sin la clave del gateway (D32): la respuesta trae `avisos`. Inf.
- **Migración `0002_despliegue_orden.sql`:** `cuadrilla.orden` (las que ya existían conservan su orden de creación) y la tabla `despliegue` (a lo más uno abierto por cuadrilla; un despliegue cerrado no se modifica). La prueba "desde la versión 1" ya no puede poblar con los repositorios (escriben `orden`), así que usa SQL del esquema v1, y comprueba el orden migrado. Ver.
- **Repositorios** (`db/cuadrillas.py`): `desplegar`, `replegar`, `reordenar` y `registro_despliegues` (D58: integrantes con sus propias horas, recortadas al despliegue; tiempo total; la tarea vigente al salir), todos con bitácora. `vigentes` ordena por `orden` y entrega la hora de ingreso de cada integrante y el despliegue en curso. Cerrar el incidente y disolver una cuadrilla aplican D59. La bitácora de una asignación ahora incluye el nombre. Ver. (pruebas)
- **Foto:** cada bombero trae `desplegado_desde` (el más tardío entre el despliegue y su ingreso, D56) y `alerta_t_zona` (estricto: "supera"); cada cuadrilla, su despliegue en curso y su alerta ("Rotar"). La alerta de T_zona no es un estado del motor (D43 no la incluye): va aparte, como en la maqueta. La consola registra `+t_zona` y `desplegada+rotar`. Inf.
- **Simulador:** arma las cuadrillas al enlazar (11:22), en el orden de la maqueta (C1–C4), y las despliega a la hora de la escena. La lista ya no empieza por C3. C3 pasa T_zona (3 h 05 > 3 h) y sus cinco integrantes tienen la alerta. Ver. (prueba)
- **`refrescar()` asigna todo de una vez**, sin esperas entre medio: la evaluación periódica, que corre en el mismo bucle, nunca ve una mezcla de datos nuevos y viejos tras una acción. Inf.
- **UTM** (`geo/utm.py`): la zona se fuerza al parámetro `[geo]`, para que todo el incidente quede en la misma grilla. Con el hemisferio forzado, la librería `utm` 0.9 no devuelve la banda, así que se calcula aparte desde la latitud ("H"). Se entregan metros completos; los dígitos esperan al GTO (D36). Ver.
- **Hallazgo de FastAPI 0.165:** `app.routes` ya no muestra las rutas de un router incluido. La prueba de P0 que buscaba `/api/demo` en `app.routes` habría pasado sin comprobar nada; ahora lista las rutas desde OpenAPI y, además, hace una petición real. Ver.
- **Sin dependencias nuevas.** El SSE usa `StreamingResponse` con un formato propio (no el `EventSourceResponse` nuevo de FastAPI), para probar el generador sin la capa de rutas. `ruff` se corrió una vez con `uvx` (solo las reglas F y B) y no se agregó al proyecto.

**Hallazgos y preguntas abiertas.**
1. ~~Cuadrilla desplegada al cerrar el incidente (H.1)~~: resuelto por el autor el 01-12 como D59, registrado en el Anexo F (desde el 17-12, base Decisiones de Notion). La pregunta incluía disolver una cuadrilla desplegada y así quedó en el repositorio (`disolver(..., replegar=True)`); el autor puede corregirlo. B4 no tiene una ruta para disolver: P5 decide si la necesita.
2. ~~Desenlazar a un bombero que está en una cuadrilla~~: resuelto por el autor el 01-12 como D63 (Anexo F; desde el 17-12, base Decisiones de Notion). Ver el apartado "D63" más abajo.
3. **Desplegar una cuadrilla vacía o de una persona** no se impide: el mínimo de integrantes es PV con el GTO (SW-ASG-05).
4. **Cómo se ve la alerta de T_zona por bombero** (A9) es tema de P4: la foto la entrega por fila y por cuadrilla.
5. **Requisitos con la parte del servidor implementada en P3:** SIS-INT-03 (aviso en ≤ 5 s y reanudación, con el simulador; el adaptador serie llega en P8), SIS-CON-05 (tiempo desplegado por bombero y alerta de T_zona), SIS-CON-09 y SW-ASG-04 (hora y perfil de cada acción por la API), SW-ASG-03, SW-UI-06 (orden del CI, D57) y SW-UI-08 (seq y Last-Event-ID). SIS-INT-04 tiene lista la parte del servidor (el pulso); el aviso es de P4. El autor decide si pasan a "Implementado".

**D63: desenlazar y cambiar de equipo (01-12-2026, misma sesión, después del commit de P3).** El autor eligió la opción B (aviso y confirmación) y aprobó el motivo obligatorio, el rechazo con un mayday sin cerrar, la acción "Cambiar equipo" y el último usuario en la alarma. Registrado en el Anexo F (desde el 17-12, base Decisiones de Notion). (Se iba a registrar como D60, pero el chat de firmware registró D60–D62 en paralelo.)
- **Por qué no rehacer el enlace para cambiar de equipo** (respuesta al autor): cada enlace crea un bombero nuevo, así que la persona quedaba duplicada en la bitácora y en el registro de despliegues; su tiempo desplegado volvía a cero (D56) y se apagaba la alerta de T_zona; desaparecía de la lista entre un paso y otro; si era líder, la cuadrilla quedaba sin líder; y su llegada (SCI 211) se duplicaba. `cambiar_equipo` cierra y abre el enlace en el mismo instante para el mismo bombero. Inf.
- **API:** `DELETE /api/enlaces/{equipo}` pasa a `POST /api/enlaces/{equipo}/desenlazar` con `{motivo, detalle?, confirmar}` (un DELETE con cuerpo no es fiable en todos los clientes). `motivo`: `sale_del_incidente` o `error_de_enlace`. Respuestas 409: `mayday_abierto` (con las alarmas) y `confirmar_desenlace` (con el aviso). Nueva `POST /api/enlaces/{equipo}/cambiar` con `{nuevo_dispositivo_id, detalle?}`; responde los avisos del equipo nuevo (batería, sin reporte, clave).
- **Repositorio:** `incidentes.desenlazar` y `incidentes.cambiar_equipo` (bitácora `equipo_cambiado`), `cuadrillas.sacar` e `incidentes.maydays_del_equipo` (por etiqueta o por el node_id actual). `asignar` ya no le quita el equipo en silencio a otro bombero ni le da un segundo equipo a uno que ya tiene: ambos casos fallan y piden `desenlazar` o `cambiar_equipo`.
- **Foto:** la alarma de un equipo sin enlace trae `ultimo_usuario` y `desenlazado` (la última asignación cerrada de ese equipo en el incidente).
- **Pruebas:** `test_desenlace.py` (11). La suite queda en 242. Ver.
- **Extensiones por coherencia, por confirmar con el autor:** (a) el rechazo con un mayday sin cerrar vale también para cambiar de equipo y para reasignar un equipo a otra persona; (b) reasignar (`reasignar: true`) es un desenlace por error de enlace: saca a la persona anterior de su cuadrilla, y el 409 `equipo_asignado` trae el mismo aviso. Inf.
- **Para P7:** la llegada del SCI 211 (A12) debe tomarse por bombero (el primer paquete de cualquiera de sus equipos), no por equipo, para que un cambio de equipo no cree una segunda llegada. Inf.

### Revisión de coherencia antes de P4 (01-12-2026)

El autor pidió revisar ambigüedades y conflictos de los documentos de contexto antes de P4 y resolvió cada punto con preguntas.

**Decisiones** (Anexo F; desde el 17-12, base Decisiones de Notion):
- **D64:** la llegada (SIS-CON-04, SCI 211) es por bombero: el primer paquete de cualquiera de sus equipos. SIS-CON-04 y A12 ajustados. Se implementa en P7 (exportación), que hoy no tiene código.
- **D65:** orden de los banners de mayday (precisa D44). **D66:** contadores de la barra (ajuste A29). Ambos son de P4.
- **D67:** antigüedad de la última posición del mayday por desfase medido en el reloj del nodo (regla E7). Implementada en el motor.
- **D68:** con un mayday abierto tampoco se cambia ni se reasigna el equipo, y reasignar es un desenlace por error de enlace (precisa D63; ya estaba implementado así).
- **Sin decisión nueva:** el banner de mayday va sobre la columna del mapa (sección 3) y el enlace previo de P4 incluye abrir el incidente y enlazar (sección 8).

**Servidor alineado con D60–D62:**
- `puerto_privado.py`: puerto 300, formato 1, y los valores "desconocido" (modo) y "sin dato" (estado local). Deja de ser PROVISORIO; el decodificador de bytes llega en P8, con los vectores.
- `EventoRadio`: hora del fix, número de envío, segundos sin movimiento y hora del último movimiento, guardados en `extra`.
- Simulador:
  - la temperatura va en el latido de todo nodo y no en la telemetría (D61);
  - el contador parte en 0;
  - la infraestructura informa "sin dato";
  - el mayday y la cancelación llevan el número de envío y la hora del fix;
  - la inmovilidad lleva los segundos sin movimiento.
- Efecto visible: la alerta térmica del demo ahora termina con el latido siguiente (≤ 60 s) y no con la telemetría (300 s).
- Pruebas: `test_formato_d62.py` (13). La suite queda en 255. Ver.

**Documentos actualizados:** `CLAUDE.md`, `contexto-proyecto.md`, este plan, `prompt-prototipo-ci.md`, `handoff-ui.md` y `handoff-firmware.md` (v0.4, con autorización del autor). H.1: un pendiente nuevo (sensor de temperatura del nRF52840 frente a CAP-TEMP, PV) y uno resuelto (traspaso v0.4).

**Recomendación al autor:** seguir el software en paralelo con el firmware. Falta un plan de implementación del firmware (repositorio, herramientas, fases y pruebas de banco), equivalente a este, para llevarlo al chat de firmware.

### P4. Interfaz: lectura (01-12-2026)

Decisiones del autor en la sesión: sin `--demo`, las pruebas siembran los equipos (pregunta 9 de la sección 9), y desenlazar y cambiar equipo (D63) van en P5 (sección 8).

**Criterio de aceptación.** `npx playwright test`: 16 pruebas pasan, también 3 veces seguidas (`--repeat-each=3`: 48 de 48). Todas corren contra uvicorn real y Chromium. Ver.

| Criterio | Evidencia | Prueba |
|---|---|---|
| 20 bomberos sin desplazamiento a 1280 × 800 y 1180 × 820 (SIS-UI-01) | Ni la lista ni la página se desplazan; las 20 filas quedan enteras dentro de la ventana | `test_sis_ui_01_20_bomberos_sin_desplazamiento_*` |
| Parpadeo ≤ 3 destellos/s (SW-UI-09) | `document.getAnimations()` mide todas las animaciones: banner 650 ms (1,5/s, valor de la maqueta), halo del ícono 1 s y aviso del gateway 2 s | `test_sw_ui_09_parpadeo_maximo_3_destellos_por_segundo` |
| Beep tras el perfil, chip "Activar sonido" tras recargar y beep al tocarlo (D45) | Espía de Web Audio: antes del perfil no suena nada; al elegirlo, AudioContext `running` y beep de 880 Hz; un mayday nuevo suena al llegar; la cancelación, a 620 Hz; tras recargar vuelve directo a la operativa con el chip y 3,5 s sin sonido; al tocar el chip, suena | `test_sw_ui_09_d45_*` |
| Dos maydays apilados en el orden de D44 y D65 | Cuatro alarmas en los tres grupos; dentro de cada grupo, la más antigua arriba; el cancelado, con borde punteado y sin parpadeo | `test_d44_d65_*` |
| Contador de mayday según D66 | 16 OK, 3 en alerta y 1 mayday; el mayday de un nodo no identificado sube a 2 sin cambiar OK ni "en alerta"; uno reconocido sigue contando; T_zona no cuenta como alerta | `test_d66_a29_*` |
| Sin `--demo`: abrir un incidente y enlazar un wearable | Servidor sin `--demo` con la BD sembrada: código desconocido rechazado, avisos visibles, reasignar con confirmación (D68), operativa con un solo equipo y bitácora con perfil `ci` | `test_sw_ui_07_abrir_incidente_y_enlazar_sin_demo` |
| Modo sombra en todas las pantallas operativas | Visible, dentro de la ventana y de la barra de 56 px en 7 anchos (360 a 1920); también en el perfil y el enlace previo si el incidente es en modo sombra | `test_sis_seg_01_a2_*` |

- **Además:**
  - SIS-INT-04 (A24), con el servidor matado de verdad (`taskkill`): aviso en ≤ 5 s con "hace N s" y datos marcados como antiguos; al volver el servidor (otra instancia), se reconecta sola y trae el estado nuevo.
  - SW-UI-08: la recarga va directo a la operativa.
  - A25: sección "No identificados", marcador y banner "Equipo no identificado · !0badcafe".
  - A26: mayday sin incidente visible en el perfil y en el enlace previo.
  - A8 y A9: la tarjeta separa el último contacto de la antigüedad de la posición; reloj ámbar en las 5 filas de C3 y "Rotar" en su encabezado.
  - SIS-INT-01: ninguna petición sale del origen local, tampoco la API ni el SSE.
  - Todo Ver.
- `npm run check`: 0 errores y 0 advertencias. `npm run build`: pasa. `uv run pytest`: 263 (255 + 8 nuevas). Ver.
- **La aplicación corrida de verdad:** además de las pruebas, capturas a 1280 × 800, en claro y oscuro, de la maqueta y de la interfaz (perfil, enlace previo, operativa, banners apilados y sin conexión), comparadas lado a lado. Las de la interfaz quedan en `web/test-results/capturas/`. Ver.
- **Pendiente del autor:** la prueba con el WiFi apagado (como en P0) y oír el beep con los parlantes de la laptop (H.1).

**Diferencias intencionales con la maqueta** (comparación lado a lado):
- **Barra superior:** sin "Vista Técnica RF" ni "Cerrar incidente" (P7). Los contadores no filtran la lista: un filtro olvidado puede esconder a alguien. Si hace falta, se decide en P5. El operador de RF entra a la operativa hasta P7.
- **Banner:**
  - "Reconocer" y "Cerrar mayday" se ven, deshabilitados, con el orden de A7; se habilitan en P5.
  - Muestra "Activado HH:MM", lo que hace visible el orden de D65.
  - Sin distancia ni rumbo desde el PM mientras el PM no tenga posición: en el demo, el gateway no la emite (D46: GNSS en modo infraestructura por confirmar; marca manual en P7). Por lo mismo, el mapa no dibuja el PM ni los repetidores.
- **Lista:**
  - Sin casillas de selección ni barra "Armar cuadrilla" (P5).
  - El encabezado de una cuadrilla replegada dice "Replegada".
  - Las condiciones secundarias (D43) van como insignias más chicas, al lado de la principal.
  - El ícono de mayday es un punto fijo con un halo que late; en la maqueta, `animate-ping` hacía desaparecer el punto.
- **Mapa provisional:**
  - Solo la grilla, sin las curvas, la quebrada ni el camino, que eran dibujo de la maqueta.
  - Escala automática con un paso de 10 m a 50 km. Los rótulos de coordenadas van abajo para no quedar bajo los superpuestos.
  - Los marcadores usan las formas de la lista (la maqueta usaba el triángulo para toda alerta). El no identificado lleva "?", salvo en mayday: ahí manda la forma del mayday y el "?" pasa al rótulo.
  - Sin el clima (P7), los selectores de rastro y rotación (P5) ni los rastros (P6). La tarjeta de inspección no trae "Asignar / Cambiar cuadrilla" (P5).
- **Enlace previo:**
  - Sin "Cuadrilla inicial" ni "Cargar plantilla completa": armar cuadrillas es de P5.
  - Botón propio "Abrir incidente", porque enlazar exige un incidente abierto.
  - T_zona sin opción marcada (tabla 4.1). Campo Tipo: forestal o entrenamiento; el estructural es V2.
  - "Iniciar Vista Operativa" no se bloquea por los avisos: SIS-CON-07 pide avisar y D32, no bloquear. La maqueta lo bloqueaba, y sin `--demo` ningún equipo reporta, así que nunca se habilitaría.
  - Sin Quitar ni Cambiar equipo (P5).
- **Perfil:** sin la casilla de modo sombra (A3) ni la elección de incidente (A4). Un recuadro muestra el estado del servidor.
- **Rótulo "DATOS SIMULADOS"** sobre el mapa con `--demo`. A18 es de P5: se adelantó solo el rótulo, por seguridad, sin la barra del simulador.

**Diseño y decisiones menores.**
- **Estado** (`web/src/lib/stores/servidor.svelte.ts`). Guarda las entidades tal cual llegan. Un `cambios` se aplica solo si su seq es el siguiente, de la misma instancia; ante un hueco o una instancia nueva, la interfaz pide la foto completa. Si el navegador da por cerrado el EventSource, se reabre a mano con `?desde=`. Inf.
- **Reloj.** Hora del servidor de cada mensaje, avanzada con el reloj monotónico del navegador; las edades se muestran al segundo. Las horas de reloj (HH:MM) salen del texto ISO, en la hora local del servidor aunque la tablet esté en otra zona. Inf.
- **SIS-INT-04.** Aviso si pasan 2 pulsos sin mensajes (4 s con `pulso_sse_s = 2`) o si se corta el SSE. Con el servidor perdido, el aviso del gateway se oculta (su último estado ya no es confiable). La lista y el mapa llevan una trama diagonal y el rótulo "Datos antiguos". Inf.
- **Audio (A20, D45).** Se desbloquea al elegir el perfil, con el chip o con el primer toque o tecla en cualquier parte, como dice D45: "hasta el primer toque". Suena un beep cada 3,2 s mientras haya un mayday activo sin reconocer, uno inmediato con cada mayday nuevo y, para la cancelación, el patrón de la maqueta. Inf.
- **Contadores (D66).** "OK" y "en alerta" cuentan bomberos por el estado que calculó el motor. Un bombero en mayday no suma a ninguno de los dos: lo cuenta el contador de mayday. Es una interpretación; el autor puede corregirla. Inf. **Corregido el 01-12 (D75):** el bombero en mayday (también el cancelado por el bombero, mientras no se cierra) suma a "en alerta"; los contadores no filtran. `vista.contadores` y `test_d66_d75_a29_*` ajustados.
- **Geometría.** La distancia y el rumbo desde el PM y los "más cercanos" (los 2 bomberos con cuadrilla más próximos, como en la maqueta) se calculan en la interfaz desde las UTM, en el plano y en la misma zona. No son estados. Inf.
- **Colores.** Se quitó la paleta por defecto de Tailwind (`--color-*: initial`): ninguna utilidad puede usar un color fuera de los tokens. Los colores de la maqueta que no eran tokens se reemplazaron por tokens.
- **Almacenamiento local.** Tema en `localStorage` (preferencia visual, sin datos personales); perfil en `sessionStorage` (A20).

**Servidor: cambios chicos para la interfaz.**
- Cada bombero trae `avisos_enlace`, de la misma función que responde `POST /api/enlaces` (`entidades.avisos_enlace`), para que el enlace previo no derive los avisos.
- `[incidente].t_zona_opciones_min = [120, 180, 240]` en `parametros.toml`: nuevo, fuera de la tabla 4.1. Son las opciones de la maqueta, sin ninguna marcada; PV con el GTO. Lo valida `config.py` y llega en `parametros`.
- `--demo --bd data/demo-<nombre>.db` (`main.es_bd_demo`): el modo demo acepta otra BD, solo en `data/` y con el prefijo `demo`. Así las pruebas levantan servidores en paralelo sin borrar `data/demo.db` ni una BD real.
- `scripts/sembrar_equipos.py` registra wearables ficticios en una BD de prueba de `data/` (decisión del autor).
- 8 pruebas nuevas (263 en total). Sin dependencias nuevas, ni de Python ni de npm. Ver.

**Hallazgos y preguntas abiertas.**
1. **Alto de la lista (SIS-UI-01), para decidir antes de P5.** A 1280 × 800, 20 filas de 28 px y 5 encabezados de 32 px ocupan 730 de los 744 px disponibles. No cabe nada más: ni la sección "No identificados" (60 px con un nodo; `test_a25_*` lo documenta), ni el aviso "sin enlazar", ni la barra "Armar cuadrilla" de P5 (unos 57 px). La propia maqueta, con esa barra, ya desplaza la lista: O. Bravo queda oculto en la captura. Opciones:
   - llevar la barra de acciones a la columna del mapa;
   - mostrar "No identificados" y "sin enlazar" sobre el mapa, como los banners;
   - achicar los encabezados de cuadrilla.

   Inf. **Resuelto el 01-12 (D78):** la lista no cambia de alto; los avisos y "Armar cuadrilla" van en la columna del mapa.
2. **Alta de equipos sin `--demo`:** pregunta 9 de la sección 9, para P8.
3. **Posición del PM (D46):** sin ella, el banner no da distancia ni rumbo y el mapa no dibuja el PM ni los repetidores. Depende de lo que responda el chat de firmware o de la marca manual de P7.
4. **Requisitos con la interfaz de lectura implementada** (el autor decide si pasan a "Implementado"):
   - SIS-UI-01: con los 20 del escenario; ver el hallazgo 1.
   - SW-UI-02, SW-UI-07, SW-UI-08 y SW-UI-10.
   - SW-UI-09: en el navegador de la laptop; la tablet, en P5b.
   - SIS-SEG-01 y SW-SEG-01; SIS-INT-04.
   - SW-UI-06: la lectura; reordenar es de P5.
   - SIS-CON-01 (edad del contacto en cada fila), SIS-CON-02 (banner) y SIS-CON-05 (tiempo desplegado y alerta).
   - SIS-UBI-02 (antigüedad de la posición en la tarjeta) y SIS-UBI-07 (UTM en el banner y la tarjeta).

### P5. Interfaz: acciones (01 y 02-12-2026)

Decisiones del autor en la sesión, registradas en el Anexo F (desde el 17-12, base Decisiones de Notion): D81 (acciones de cuadrilla en una tarjeta que se abre desde el encabezado), D82 (nodo sin enlazar con "Enlazar y armar" o "Enlazar y desplegar"), D83 (la marca "ajeno" vale hasta deshacerla, guardada en la bitácora) y D84 ("Disolver cuadrilla" en B4, con el aviso de D59).

**Criterio de aceptación.** Ver.

| Flujo de la maqueta contra el servidor en `--demo` | Bitácora (hora y perfil) | Prueba |
|---|---|---|
| Reconocer el mayday (no lo cierra) y cerrarlo con "Confirmado por"; "Otro" exige texto; la recarga vuelve directo a la operativa (SW-UI-08) | `alarma_reconocida`, `alarma_cerrada` con la vía y el texto, perfil `ayudante_general` | `test_sis_con_09_sis_con_11_d31_*` |
| Cancelado por el bombero: visible hasta cerrarlo, solo con "Cerrar mayday" | `alarma_cerrada` (radiofrecuencia) | `test_sis_con_10_d31_*` |
| Armar cuadrilla desde el mapa (A10) con filas de ≥ 48 px (D78), aviso bajo el mínimo (D80), desplegar, subir en la lista (D57) y replegar | `cuadrilla_creada`, `miembro_agregado`, `lider_cambiado`, `tarea_cambiada`, `cuadrilla_desplegada` con `bajo_minimo: {2, 5}`, `cuadrillas_ordenadas`, `cuadrilla_replegada`, todas con perfil `operador_rf` | `test_sw_asg_01_a10_d78_d80_*` |
| Editar una cuadrilla desplegada: integrante nuevo (cuenta desde que entra, D56), líder y tarea | `miembro_agregado`, `lider_cambiado`, `tarea_cambiada` | `test_sw_asg_03_sw_asg_04_*` |
| Disolver una cuadrilla desplegada: aviso de D59 y confirmación; sus integrantes quedan en el PM | `cuadrilla_replegada`, `cuadrilla_disuelta` | `test_d59_disolver_*` |
| Nodo sin enlazar: aviso en la columna del mapa, enlace con nombre y compañeros de cualquier cuadrilla (A11), desplegado en una acción; nadie sale solo | `asignacion_abierta` … `cuadrilla_desplegada` con `bajo_minimo: {3, 5}` | `test_sw_asg_05_a11_d78_*` |
| Cambiar equipo (código desconocido rechazado); Quitar bloqueado con un mayday sin cerrar; Quitar con aviso y confirmación si está desplegado | `equipo_cambiado`, `asignacion_cerrada` con el motivo | `test_d63_d68_*` |
| No identificado: pista, marca "ajeno" (plegada; su mayday sigue a la vista), deshacer e identificar como equipo nuevo (pasa a "sin enlazar") | `nodo_ajeno` ×2, `nodo_identificado` | `test_sw_asg_06_d77_*` |
| T_zona y T_rastro desde el mapa: el servidor recalcula "Rotar" | `incidente_parametros` ×2 | `test_t_zona_y_t_rastro_*` |
| Barra del simulador solo con `--demo` (A18): mayday, corte y reconexión del gateway; no va a la bitácora | — | `test_a18_*`; sin `--demo`, la barra no aparece y `/api/demo/*` no existe (`test_sw_ui_07_*`) |
| Enlace previo sin `--demo`: Quitar con aviso de SIN REPORTE, Cambiar equipo y Armar cuadrilla | lista exacta de 10 entradas, todas con perfil `ci` | `test_sw_ui_07_*` |

- `npx playwright test`: 26 pasan (16 de P4, ajustadas a D78, y 10 nuevas); tres corridas seguidas (`--repeat-each=3`): 78 de 78. `npm run check`: 0 errores y 0 advertencias. `npm run build`: pasa. `uv run pytest`: 278 (263 + 15). Ver.
- **La aplicación corrida de verdad:** `uv run lora-beacon --demo` con la interfaz en Chromium a 1280 × 800, con un nodo sin enlazar y uno no identificado: la lista de 20 sigue sin desplazamiento (744 de 744 px) y no sale ninguna petición fuera del origen local. Capturas en claro y oscuro de la operativa con avisos, la tarjeta de cuadrilla, la tarjeta de un no identificado y los modales de cierre de mayday, armado de cuadrilla, nodo tardío e identificación, en `web/test-results/capturas/p5/` (ignorado). Ver.
- **Pendiente del autor:** revisar la paridad visual con la maqueta y decidir si se borra `artifacts/`; la prueba con el WiFi apagado.

**Diferencias intencionales con la maqueta.**
- **Lista:** sin casillas ni barra "Armar cuadrilla" (D78). "+ Armar cuadrilla" flota abajo a la derecha del mapa. Los encabezados se tocan para abrir la tarjeta de la cuadrilla (D81); los contadores siguen sin filtrar (D75).
- **Modal de cuadrilla:** un selector "Cuadrilla" (nueva o una existente) hace que el mismo modal arme y edite. En una existente no se cambia el nombre, porque `PATCH` no lo admite. El nombre sugerido es "C{n}" (la maqueta ponía "C{n} · Nueva tarea"). Filas de 52 px con "Hacer líder" de 44 px.
- **Nodo tardío:** varios compañeros, de cualquier cuadrilla, en filas de 52 px (la maqueta: un `select` con los del PM, A11); nombre y tarea de la cuadrilla en campos separados; dos botones (D82); exige al menos un compañero.
- **Cierre de mayday:** "Otro" exige texto no vacío, la regla del servidor (la maqueta pedía más de 2 caracteres). El texto dice el estado actual, también "Activo, sin reconocer" (A7).
- **Avisos en la columna del mapa (D78):** "sin enlazar" con "▲" y "Enlazar ahora"; "No identificados" con filas de ≥ 44 px que abren la tarjeta del nodo; "Ajenos (n)" plegada.
- **Selectores de rastro y rotación:** controles de 36 px (en la maqueta, ~20 px). T_rastro se guarda, pero los rastros se dibujan en P6.
- **Barra del simulador:** una sola fila con desplazamiento horizontal, para no quitarle alto al mapa; con un selector de equipo y más inyecciones (se mueve, se enfría, nodo no identificado y su mayday). Botones de 36 px: es una herramienta de demo.
- **Enlace previo:** "Armar cuadrilla" en lugar de "Cuadrilla inicial" y "Cargar plantilla completa"; "Cambiar equipo" en los equipos con avisos (como la maqueta) y "✕ Quitar" de 44 px.
- **Tarjeta de inspección:** "Cambiar equipo" y "Quitar" además de "Asignar / Cambiar cuadrilla"; la de un no identificado trae la pista, "Identificar nodo" y "Marcar ajeno".

**Diseño y decisiones menores.**
- **Un modal a la vez** (`stores/modal.svelte.ts`), dibujado en `App.svelte`: el cierre de un mayday sin incidente (D48) funciona también en el enlace previo. En la pantalla de perfil, sin perfil elegido, los botones del banner quedan deshabilitados. Escape cierra; tocar el fondo no (con guantes se perdería lo escrito). Inf.
- **La interfaz no cambia nada por su cuenta:** cada acción va por `acciones.operar` con `X-Perfil` y el resultado llega por el SSE (SW-CON-03). Inf.
- **Nodo tardío en dos peticiones** (enlace y cuadrilla con `desplegar`). Si la segunda falla, la persona queda en "Sin asignar · en PM", no desplegada, y un aviso lo dice. Armar y desplegar sí van en una sola transacción. Inf.
- **Disolver:** una cuadrilla replegada se disuelve tras la confirmación del modal; una desplegada, recién después del aviso de D59 que responde el servidor.
- **Mapa (hallazgo):** el rótulo de un marcador vecino tapaba el marcador de al lado y se llevaba el toque (I. Navarro y O. Bravo están a 17 px). Los rótulos ya no reciben toques y cada marcador tiene un área de toque de 14 px de radio. Ver. (prueba)
- **Tarjetas** con alto máximo igual al del mapa y desplazamiento propio: con varios avisos el mapa se achica.
- **Servidor:**
  - `[incidente].n_min_cuadrilla = 5` (tabla 4.1, D74) y `ventana_pista_s = 600` (nuevo, fuera de la tabla 4.1), validados en `config.py`.
  - `desplegar` registra los integrantes y, bajo el mínimo, `bajo_minimo` en la bitácora (D80); `POST /api/cuadrillas` acepta `desplegar` (D82); rutas `disolver` (D84) y `ajeno` (D83).
  - La marca "ajeno" se lee de la bitácora (`personal.nodos_ajenos`): manda la última entrada de cada node_id. Sin migración.
  - La pista se calcula en la foto, que es pura (`foto.pistas`), y llega en cada no identificado con el equipo, el bombero, los segundos y la distancia.
- **Pista automática (D77), criterio:** los equipos registrados que están SIN REPORTE y cuyo último contacto fue a lo más `ventana_pista_s` antes del primer paquete del desconocido, del más cercano en el tiempo al más lejano. El primer intento no exigía SIN REPORTE y sugería cualquier equipo activo cuyo latido llegó segundos antes (en el demo, S. Reyes "4 s antes"); se corrigió. Consecuencia: la pista aparece cuando el equipo viejo pasa a SIN REPORTE, hasta 135 s después del cambio de node_id (D42). Inf.
- **Sin dependencias nuevas**, ni de Python ni de npm. Ver.

**Hallazgos y preguntas abiertas.**
1. **Ventana de la pista (600 s) y su criterio:** propuestos por el agente, Inf. Se validan con los pasos del protocolo con el GTO.
2. **Alto de la columna del mapa:** a 1280 × 800, con un aviso "sin enlazar", un no identificado y la barra del simulador, el mapa queda en ~300 px; con más avisos, la columna se desplaza (la lista no). P6 debe considerarlo al elegir el zoom del mapa. Inf.
3. **Nodo tardío no atómico:** si el autor prefiere una sola transacción, se puede agregar una ruta que enlace y arme a la vez. Inf.
4. **Requisitos con la interfaz de acciones implementada** (el autor decide si pasan a "Implementado"): SIS-CON-09, SIS-CON-10 y SIS-CON-11 (reconocer, cancelado visible y cierre con "Confirmado por"); SW-ASG-01 a SW-ASG-06; SW-UI-06 (reordenar); SIS-CON-05 (desplegar y replegar desde la interfaz); SW-UI-08 (verificada otra vez tras acciones).

**Revisión del autor (02-12-2026).** El autor está conforme con el aspecto visual y eliminó `artifacts/`; la maqueta queda en el historial de git (`git show 056d5ff:artifacts/maqueta-ci-referencia.html`). Desde P6, la referencia visual es la interfaz de `web/` (CLAUDE.md y el prompt actualizados).
- **Prueba con el WiFi apagado:** hecha por el autor (pendiente de P0 y P4). La página carga sin red.
- **"No aparece ningún aviso de pérdida de conexión"**, ni al apagar el WiFi ni con "Desconectar USB GW":
  - *WiFi apagado:* es lo esperado. La laptop abre la interfaz en `localhost` y el gateway va por USB, así que el WiFi no participa en ninguno de los dos enlaces. El aviso de SIS-INT-04 ("Sin conexión con el servidor") se prueba en la laptop deteniendo el servidor; con WiFi solo se prueba en la tablet (P5b). Ver.
  - *"Desconectar USB GW":* el aviso sí aparecía (en 1,3 s), pero era la pastilla de la maqueta: ámbar pálido, chica y con un desvanecimiento que la hacía casi invisible. **Corregido:** la pastilla de la barra ahora es ámbar sólido, fija y con "▲" (distinta de la "✕" de SIS-INT-04); hay un aviso en la columna del mapa con la hora del corte y lo que implica (los estados no se actualizan y, a los 135 s, cada bombero pasa a SIN REPORTE); y un toast al perder y al recuperar el enlace, que la maqueta tenía y no se había portado. Sin `--demo` (sin fuente hasta P8), el mismo aviso dice "Sin fuente de datos". Prueba: `test_a18_*` y `test_sw_ui_07_*`. Ver.
- **Nodo tardío:** el autor mantiene los dos botones (D82) y pidió que el bombero recién enlazado pueda ser el líder. El modal muestra una fila fija para él, con "Hacer líder". Es coherente con SW-ASG-01 y D82, así que no hay decisión nueva. Prueba: `test_sw_asg_05_a11_d78_*`. Ver.
- `npx playwright test --repeat-each=3`: 78 de 78. `npm run check`: 0 y 0.
- **Hallazgo:** a 1366 × 768, una resolución común en laptops, la lista de 20 ya no cabe: O. Bravo queda cortado, y el navegador, con sus barras, deja aún menos alto. SIS-UI-01 y D34 se fijaron para la tablet (1280 × 800 y 1180 × 820), así que no es un incumplimiento, pero la laptop del PM también muestra la operativa. Queda como pregunta para el autor: ¿qué resolución tiene la laptop del PM, y debe caber ahí también? Inf.

### P6. Mapa offline (02-12-2026)

Decisiones del autor en la sesión:
- **D85**, fuente del mapa: OpenStreetMap (Protomaps) más el relieve de Mapterhorn, con las curvas de nivel generadas en la interfaz. Registrada en el Anexo F (desde el 17-12, base Decisiones de Notion).
- **Zona de prueba:** la comuna de Padre Hurtado.
- **Simulador:** emite la posición GNSS de los repetidores y del gateway (la rama GNSS de D46). El mapa usa la del gateway como PM mientras no exista la marca manual de P7 (D76).
- **Orden de fases:** P5b sigue pendiente. El autor pidió P6 antes, y P6 no depende de P5b.

**Criterio de aceptación.** Ver.

| Criterio | Evidencia | Prueba |
|---|---|---|
| Con la red apagada, el mapa se ve | La prueba corta toda petición fuera del origen local. MapLibre carga y lee el mapa base y el relieve con Range (todas las respuestas son 206). También funciona en modo oscuro, con 0 peticiones externas, 0 fallidas y 0 errores de consola | `test_sw_ui_04_d39_mapa_offline_con_range_sin_red_y_sin_errores` |
| Sin el archivo `.pmtiles`, cae a la grilla UTM sin errores | Sin archivos, `/api/mapas` responde vacío, no se pide ningún `.pmtiles` y la grilla muestra a los 20, con 0 errores. Si la lista anuncia un mapa y el archivo responde 404, la interfaz también cae a la grilla, sin errores de la página. En ese caso el navegador sí registra el 404 en la consola | `test_sw_ui_04_sin_pmtiles_cae_a_la_grilla_sin_errores`, `test_sw_ui_04_archivo_que_no_carga_cae_a_la_grilla` |
| Rastros por T_rastro (SIS-UBI-03) | Por defecto se ven los últimos 30 min. Con "Todo", el recorrido crece desde la apertura y, al volver a 30 min, se recorta otra vez. Ambos cambios quedan en la bitácora. Una posición nueva que llega por SSE alarga el rastro sin pedir la foto de nuevo | `test_sis_ubi_03_rastros_segun_t_rastro` |
| Repetidores con batería y alimentación, y el PM (SW-UI-05) | REP-01 "(ext.)", REP-02 "(84%)" y "Puesto de Mando". Con el PM ubicado, el banner del mayday muestra la distancia y el rumbo | `test_sw_ui_05_d46_*` |
| SIS-UI-01 con el mapa | La lista de 20 cabe sin desplazamiento a 1280 × 800 y a 1180 × 820 | `test_sw_ui_04_d39_*`, `test_sis_ui_01_con_mapa_*` |
| Servidor | Formato PMTiles: ids de tesela según la especificación v3 y lectura de la cabecera. Lista de zonas y omisión de archivos dañados. Range con respuesta 206 y bytes exactos. Solo se sirven archivos de la carpeta. T_rastro en segundos. Recorrido por bombero tras un cambio de equipo, con la posición del mayday según E7. La infraestructura simulada emite su posición | `server/tests/test_p6_mapa.py` (19) |

- `uv run pytest`: 297 pruebas (278 + 19).
- `npx playwright test`: 32 pruebas (26 + 6); con `--repeat-each=3`, 96 de 96 (corrida intermedia) y, con la versión final, `--repeat-each=2`: 64 de 64.
- `npm run check`: 0 errores y 0 advertencias.
- `npm run build`: pasa. Avisa de un trozo mayor que 500 kB (hallazgo 7).

Ver.

- **La aplicación, corrida de verdad** con los mapas reales y Chromium a 1280 × 800:
  - Demo sobre el recuadro del escenario: el mapa queda listo en menos de 1 s, con 27 lecturas Range y 0 peticiones externas.
  - Zona de Padre Hurtado, sin `--demo`, con un incidente abierto y sin posiciones: muestra la zona más grande, con los nombres en español y los acentos correctos.
  - Capturas en claro, en oscuro y con zoom. Verificado que el cambio de tema conserva el zoom.

  Ver.
- **Prueba con el WiFi apagado de verdad:** hecha por el autor el 02-12. El sistema funciona sin problemas.

**Diseño y decisiones menores.**
- **Dos archivos por zona, no uno** (el plan decía "un archivo por zona"):
  - `<zona>.base.pmtiles`: teselas vectoriales MVT con zoom máximo 15.
  - `<zona>.terreno.pmtiles`: teselas raster WebP de 512 px en codificación terrarium, con zoom máximo 12.
  - `<zona>.json`: origen, licencia, atribución, codificación y tamaño de tesela.

  Son dos fuentes con tipos de tesela distintos, y unirlas exigiría recodificar con otras herramientas. Para Padre Hurtado pesan 4,4 MB y 2,3 MB (recuadro de 15 × 14 km). Los tres archivos se ignoran en git. Ver.
- **Generador** (`scripts/generar_mapa.py`):
  - Recorta los mapas con la herramienta `pmtiles` (go-pmtiles 1.31.2, BSD-3). Es una herramienta de desarrollo que se baja una vez, como el Chromium de Playwright, y no se versiona.
  - Busca el build de Protomaps más reciente de los últimos 8 días (Protomaps guarda una semana).
  - Escribe a un archivo `.parcial` y lo renombra al final, así una descarga cortada no deja un mapa a medias.
  - Verifica la cabecera de lo que escribe.
  - Usa un User-Agent genérico, sin datos del proyecto: el servidor de builds rechaza (403) el agente por defecto de Python.

  Ver.
- **Atribución:**
  - Mapterhorn no tiene una fuente chilena en su catálogo, así que en Chile usa Copernicus GLO-30 (30 m). Verificado en `attribution.json` el 02-12.
  - La atribución de OpenStreetMap y de Copernicus va en el pie del mapa. El texto completo se ve en el `title`.

  Ver.
- **Zona que se muestra** (`stores/mapas.svelte.ts`):
  - Con posiciones, la zona que contiene su centro; si hay varias, la más chica.
  - Sin posiciones, la más grande (la jurisdicción).
  - Si ninguna contiene las posiciones, la grilla.

  El escenario del demo estaba en la zona norte de Santiago, fuera de Padre Hurtado (se trasladó después del cierre; ver más abajo). Para verlo sobre un relieve real, se generó también la zona `escenario-demo` (6 × 6 km). Inf.
- **Un solo SVG para los dos modos** (`map/Mapa.svelte`, que reemplaza a `MapaGrilla.svelte`):
  - Los marcadores, sus formas, el área de toque de 14 px, `data-marcador` y las tarjetas son los de P4 y P5. Ahora se proyectan con `map.project` o con la grilla.
  - Sobre el mapa, cada línea de la grilla UTM es una polilínea calculada con proj4 y se ve la convergencia de meridianos.
  - Norte arriba: sin rotación ni inclinación.
  - Botones de 44 px: "+", "−" y "Encuadrar a todos".
  - El encuadre inicial reserva el espacio de los superpuestos.

  Inf.
- **Estilo propio** (`map/estilo.ts`), sin el paquete de estilos de Protomaps:
  - Solo usa tokens, leídos en tiempo de ejecución.
  - Sin verde de vegetación, porque el verde es "OK" (D34). Solo se rellena el uso de suelo urbano.
  - En modo oscuro, los caminos van en gris medio con borde oscuro, para mantener el contraste.
  - Al cambiar de tema se rearma el estilo con `setStyle`, sin volver a crear el mapa. Así se conservan el zoom y el encuadre del operador.

  Inf.
- **Glifos:** `web/public/glifos/` trae Noto Sans Regular e Italic de `protomaps/basemaps-assets`, con licencia OFL incluida.
  - Rangos 0–767 y 8192–8447: Latin-1, Latin Extended y puntuación. Unos 730 kB, versionados.
  - MapLibre necesita glifos PBF para dibujar nombres, e Inter no los tiene.
  - Un nombre con un carácter fuera de esos rangos pediría un rango que no existe (404). PV para los nombres de OSM en Chile.
- **Curvas de nivel** (`map/relieve.ts`):
  - maplibre-contour genera las curvas en el hilo principal.
  - Su gestor lee el relieve del PMTiles con un `getTile` propio, porque su lector por defecto hace `fetch` por URL.
  - Separación de 25/100 m en z12 y de 10/50 m en z14. No baja de 10 m, porque el dato es de 30 m.

  Inf.
- **Hallazgos técnicos de MapLibre 6:**
  - **Worker.** MapLibre 6 calcula en tiempo de ejecución la URL de su worker, junto a su `.mjs`, y Vite no lo copia. Se empaqueta con `?worker&url` y `setWorkerUrl`. Ver.
  - **CSS.** Su hoja de estilos va sin `@layer` y le gana a las utilidades de Tailwind v4: dejaba el contenedor en `position: relative`, con alto 0. Se resolvió con un envoltorio. Ver.
  - **Expresiones.** El `interpolate` por zoom tiene que ir arriba, con el `match` adentro. Ver.
- **Escritor PMTiles mínimo** (`geo/pmtiles.py`, solo para pruebas):
  - Lo verifica `pmtiles verify`.
  - Deduplica los contenidos iguales.
  - Una tesela de 0 bytes rompe la lectura: la librería pide un rango vacío y el servidor responde 416. Por eso el mapa sintético usa una tesela MVT mínima (la capa `earth`).

  Ver.
- **Rastros:**
  - `GET /api/rastros` usa la ventana de T_rastro contada desde la hora del servidor.
  - Atribuye cada posición a quien tenía el equipo cuando llegó (D63).
  - Incluye la posición del mayday y de la cancelación cuando se conoce la hora del fix, en esa hora, igual que el motor (E7, D67).
  - La interfaz agrega las posiciones que llegan por SSE y vuelve a pedir la foto al cambiar de incidente o de T_rastro, o al reconectar.
  - El color sigue el estado actual del bombero, como en la maqueta. Se agrega el gris de "sin reporte".
  - `config.segundos_t_rastro` valida al arrancar las opciones de T_rastro.

  Ver. (pruebas)
- **Servidor:**
  - `api/mapas.py` no usa la BD ni el perfil.
  - El nombre del archivo se valida con una expresión regular y debe estar dentro de la carpeta.
  - El Range lo atiende el `FileResponse` de Starlette 1.10.
  - Nueva opción `--mapas <carpeta>` (por defecto, `maps/`).
  - Las pruebas de la interfaz usan una carpeta inexistente: grilla, como en P4 y P5. Las de P6 generan un mapa sintético con `scripts/mapa_sintetico.py`.

  Ver.
- **PM:** el PM es la posición del gateway desde P4. Con el GNSS simulado, el banner muestra la distancia y el rumbo desde el PM, y se ajustó la prueba de P4 que afirmaba lo contrario. Ver.
- **Dependencias nuevas (npm):**
  - `maplibre-gl` 6.20.0, `pmtiles` 4.5.0 y `proj4` 2.23.0. Las tres ya estaban en D39.
  - `maplibre-contour` 0.2.0 (BSD-3). Es nueva y la justifica D85: genera las curvas desde el relieve sin otro archivo ni herramientas de SIG.
  - Ninguna nueva en Python.

**Hallazgos y preguntas abiertas.**
1. **Recuadro de Padre Hurtado** (`--bbox=-70.88,-33.63,-70.72,-33.50`, la comuna con margen). Cubre Las Violetas: el demo se trasladó ahí después del cierre. Ver.
2. **Resolución del relieve:** 30 m (GLO-30). Las quebradas angostas pueden no verse en las curvas. Hay que validarlo con el GTO en terreno. Inf.
3. **Cobertura de OSM en la jurisdicción** (senderos, quebradas y caminos forestales): es desigual y hay que revisarla con el GTO. Inf.
4. **ODbL:** los PMTiles son una base de datos derivada. Si se distribuyen fuera del cuerpo, rige el "compartir igual". Para uso interno basta la atribución, que ya se muestra. Inf.
5. ~~**PM en P7:** hoy se usa sola la posición del gateway. P7 debe implementar la marca manual (D76) y decidir cuál manda cuando existen las dos.~~ Resuelto el 02-12 con D86 (ver "Después del cierre").
6. **En la tablet (P5b):** queda por medir el rendimiento de MapLibre (WebGL) y de las curvas en el hilo principal. Si hay tirones, las curvas pueden pasar a un worker (`worker: true` en maplibre-contour). PV.
7. **Tamaño del paquete:** 1,44 MB de JS (418 kB con gzip) más el worker de MapLibre (556 kB). Se sirve desde `localhost` o desde la APK. Si la carga inicial en la tablet resulta lenta, se puede separar MapLibre con `import()`. Inf.
8. **Pie del mapa:** sin posiciones, muestra "UTM 19S" (la zona con el hemisferio), no la banda de latitud. Viene de P4. Es un detalle visual y se resuelve cuando el GTO fije la zona y los dígitos (D36).
9. **Requisitos con P6 implementado** (el autor decide si pasan a "Implementado"):
   - SW-UI-04, con la zona de prueba.
   - SIS-UBI-03.
   - SW-UI-05, con datos simulados. El GNSS real depende del firmware (H.1).
   - SW-UI-11: la parte del terreno. El clima es de P7.

**Después del cierre (02-12-2026, respuestas del autor).**
- **WiFi apagado de verdad:** el autor lo probó y el sistema funciona sin problemas.
- **D85:** el autor la concilia con la ERS viva.
- **D86 (PM):** el PM aparece solo con el GNSS del gateway y se corrige con un solo diálogo al tocar su ícono. La corrección manda, el diálogo ofrece volver a la del gateway y cada cambio queda en la bitácora. Registrada en el Anexo F (desde el 17-12, base Decisiones de Notion). Se implementa en P7, con la pregunta 11 de la sección 9.
- **Escenario del demo trasladado a Las Violetas, Padre Hurtado:**
  - `escenario_maqueta.py` conserva las coordenadas de la maqueta y las traslada con `_aqui()`, así que distancias y rumbos al PM son los mismos.
  - El PM queda en 19H 326400 E 6285950 N (−33,5520, −70,8700), al sur del Camino Las Violetas, con los cerros al norte. Se ubicó con los nombres de OpenStreetMap del mapa offline, sin consultar servicios externos. OSM no tiene un lugar llamado "Las Violetas Sur": el otro "Las Violetas" de la zona es un pasaje urbano en Peñaflor. Inf.
  - El escenario cae ahora en el mapa `padre-hurtado`, y se borraron los archivos de `escenario-demo`. Captura de la aplicación con el demo: mapa listo, 0 peticiones externas. Ver.
  - Ninguna prueba dependía de las coordenadas absolutas: 297 en pytest y 32 en Playwright. Ver.
- **Corrección de una prueba:** en `test_sw_ui_04_sin_pmtiles_cae_a_la_grilla_sin_errores` faltaba un `await` en la última verificación del canvas. Fallaba a veces, según el tiempo de la corrida.
- **Propuesta: capa satelital** (pregunta 10 de la sección 9; espera la aprobación del autor):
  - *Para qué sirve en forestal:* muestra el tipo de vegetación (combustible), las cicatrices de incendios anteriores, los cortafuegos y las huellas que OSM no tiene. Se usa como capa opcional ("Mapa / Satélite"), atenuada bajo los marcadores para no perder el contraste de los colores de estado (D34).
  - *Fuente con licencia para uso offline:* las imágenes Sentinel-2 de Copernicus, con licencia libre y atribución, como el relieve. Resolución de 10 m. Inf. (la licencia de los datos de Copernicus está por confirmar para las imágenes, como se hizo con el relieve)
  - *Fuentes descartadas:*
    - El mosaico armado de EOX (Sentinel-2 cloudless) es CC BY-NC-SA 4.0 solo para uso no comercial. Para uso comercial exige licencia pagada y prohíbe redistribuir los datos, lo que choca con la orientación a producto. Ver.
    - Esri, Google y Bing no permiten guardar sus teselas para usarlas sin conexión fuera de sus productos. Inf.
  - *Peso para la zona de Padre Hurtado (15 × 14 km),* con teselas de 256 px de unos 25 a 50 kB:

    | Detalle | Zoom | Teselas | Peso |
    |---|---|---|---|
    | 10 m (Sentinel-2) | 14 | 108 | 3–5 MB |
    | 2 m | 16 | 1 233 | 30–60 MB |
    | 1 m | 17 | 4 655 | 120–230 MB |

    Inf.
  - *Fuentes de alta resolución:* sobre 10 m, las únicas opciones son comerciales o las ortofotos del Estado (IDE Chile o SAF), cuya licencia hay que verificar. PV.
  - *Rendimiento:* la imagen de 10 m pesa poco en la interfaz, unas decenas de lecturas Range por vista, como el relieve. Inf.
  - *Costo de armarla:* hay que elegir escenas sin nubes y armar el mosaico en el script. Eso agrega herramientas de SIG al generador (por ejemplo, GDAL), solo en desarrollo.

**Capa satelital (D87, aprobada por el autor el 02-12 e implementada como complemento de P6).**
- **Fuente y licencia:** Sentinel-2 L2A en color verdadero (activo `visual`, 10 m), de los COG públicos de AWS Open Data, buscados en el catálogo STAC Earth Search. El aviso legal de la Comisión Europea permite reproducir, distribuir y modificar, con el aviso "Contains modified Copernicus Sentinel data [año]", que se agrega a la atribución de la zona. Ver. (aviso legal leído el 02-12)
- **Generador** (`scripts/generar_satelite.py`):
  - Elige las escenas con menos nubes de los últimos 12 meses (`--desde`, `--hasta` y `--nubes` lo cambian). Si una escena no cubre toda la zona, completa con la siguiente.
  - Reproyecta a Web Mercator y arma teselas WebP de 256 px, del zoom 8 al 14. Bajo el zoom 14 promedia pesando la transparencia, así el borde sin imagen no oscurece.
  - Escribe con `geo/pmtiles.escribir`, que ahora rechaza un directorio que no cabe en los 16 KiB que exige la especificación. Por eso el recuadro se limita a 0,4° por lado.
  - Agrega la capa y la atribución a `<zona>.json`.
  - **Dependencias:** rasterio (con GDAL) y Pillow, solo para este script, con `uv run --with`. No entran al servidor ni a `pyproject.toml`. Ver.
- **Padre Hurtado:** 1,2 MB, 100 teselas, una escena del 07-04-2026 con 0 % de nubes, generada en 42 s. Ver.
- **Servidor:** `GET /api/mapas` informa la capa `satelite` (o `null`) y `/mapas/<zona>.satelite.pmtiles` se sirve con Range, como las otras.
- **Interfaz:**
  - Selector "Mapa / Satélite" de 44 px sobre los botones de zoom, solo si la zona trae la capa.
  - La imagen reemplaza el suelo, el uso urbano, el agua y el sombreado. Encima siguen cauces, curvas, caminos, nombres, la grilla y los marcadores.
  - La imagen va atenuada: saturación −25 % y brillo máximo 92 % en claro; −45 % y 60 % en oscuro.
  - La vista se guarda en el equipo (`localStorage`), como el tema. Por defecto, el mapa.
  - Capturas en claro y en oscuro sobre Las Violetas: los marcadores y los rótulos se leen; 0 peticiones externas y 0 errores. Ver.
- **Pruebas nuevas:**
  - pytest (2): la capa en la lista y el rechazo del directorio de más de 16 KiB.
  - Playwright `test_d87_vista_satelite_offline_y_recordada`: con la red cortada, por defecto no se pide la imagen; al elegir "Satélite" se lee con Range; la vista se mantiene con el tema oscuro y al recargar.
  - Sin mapa, el selector no aparece.
  - El mapa sintético trae una capa satelital en damero.
- **Hallazgos:**
  1. A 10 m se distinguen campos, quebradas, caminos y manchas de vegetación, pero no a una persona ni un sendero angosto. Sobre el zoom 14 la imagen se amplía y se ve borrosa. Ver.
  2. La escena elegida es la menos nublada del año, no la más reciente. Antes de una temporada conviene regenerarla con `--desde` para tener el estado actual de la vegetación y de los incendios del año. Inf.
  3. Earth Search avisa que se pausó la carga del archivo histórico a pedido del proveedor. Las escenas recientes siguen llegando. Si el catálogo cambia, el script falla con un mensaje y no deja archivos a medias. PV.

### P7. Vista RF, cierre y exportación (03-12-2026)

**Criterio de aceptación y verificación.**
- `uv run --no-sync --project server pytest -q`: **307 pasan** (incluye migraciones v1→v3 y v2→v3 sin pérdida de datos, API de clima/PM/infraestructura, exportación de los 4 CSV con BOM UTF-8 + UTM WGS-84 + marca provisoria CONAFOR, llegadas D64, bloqueo D49, confirmación D59 y reproducción A21). Ver.
- `npm --prefix web run check` (`svelte-check --fail-on-warnings`): 0 errores, 0 advertencias; `npm --prefix web run build`: compila sin errores. Ver.
- `npm --prefix web run test:e2e`: **37 pasan** (incluye 4 pruebas de P7 sobre Vista RF, 0 peticiones externas, capturas 1280×800 en modo claro/oscuro, clima manual, edición y reversión de PM y repetidor, bloqueo de cierre con mayday, confirmación de cuadrillas desplegadas, descargas CSV y reproducción temporal). Ver.
- Servidor real (`lora-beacon --demo --puerto 8000` sirviendo `web/dist`): verificado extremo a extremo sobre HTTP (`GET /`, `/api/estado`, `PUT /api/clima`, `PUT /api/pm`, `POST /api/incidentes/{id}/cerrar` con 409 D49/D59 y cierre posterior, 4 CSV con BOM y marca provisoria, y `GET /api/incidentes/{id}/reproduccion` con 128 cuadros y 3 hitos). Ver.

**Dependencias.**
- Ninguna dependencia nueva en Python (`server/pyproject.toml`) ni en npm (`web/package.json`). Se usa `csv` e `io` de la biblioteca estándar de Python. Ver.

**Decisiones de arquitectura e implementación.**
- **Modularidad para Multipantalla (`PanelRF.svelte`):** la vista técnica de radiofrecuencia (`A16`, `A17`, `A23`, `D64`, acceso a clima manual `A15` y edición de PM/repetidores) se implementó en `web/src/lib/components/PanelRF.svelte` como componente autocontenido sin `TopBar` ni marco de pantalla completa (props opcionales: `onvolver?: () => void`, `compacto?: boolean`). `web/src/lib/screens/RF.svelte` solo lo envuelve con `TopBar` de 56 px y `PilaMayday`. Inf.
- **Migración `0003_clima_posiciones.sql` (`user_version = 3`):** tablas `clima`, `pm_posicion` e `infra_posicion` en modo `STRICT` con actualización sin pérdida desde v1 y v2 y registro en `bitacora` con hora y `X-Perfil`. Ver.
- **Pregunta 11 (PM sin GNSS del gateway):** se implementó según la respuesta preliminar de §9 mediante `ModalPosicionPM.svelte`, accesible desde la tarjeta del gateway en `PanelRF`, desde el marcador `GW-01` en el mapa y mediante la píldora `+ Marcar PM` en `Operational.svelte` cuando aún no existe posición del PM; incluye el botón `Marcar punto en el mapa` sobre MapLibre y sobre la grilla UTM. Cerrada como decisión `D88` el 03-12-2026 en **Decisiones (Anexo F)** en Notion. Ver.
- **Retención al cerrar (`SIS-DAT-01`):** como `SIS-DAT-04` y `T0.2` (Comité de Ética) aún no fijan el plazo ni el criterio de borrado/anonimización y `SW-DAT-04` exige conservar el incidente cerrado para exportar los CSV y ejecutar la reproducción en `Closed.svelte`, el cierre marca el incidente como cerrado y conserva íntegros los registros para exportación y reproducción; la purga automática queda pendiente de `T0.2`. PV.
- **Formato provisorio SCI 211 / SCI 204 (`A13`):** los CSV `sci211.csv` y `sci204.csv` incluyen fila inicial y metadato explícito de formato provisorio (referencia CONAFOR, `T0.7`) hasta validar la planilla oficial chilena. PV.
- **Capa de rótulos y barra superior:** en `Mapa.svelte` los rótulos `<text>` se mueven a una capa `<g pointer-events="none">` sobre los marcadores (con `<desc>` dentro de `<g data-marcador>` para accesibilidad y pruebas) para evitar que el texto desplace el centro del botón SVG e intercepte clics en marcadores cercanos (ej. `REP-01` junto a `GW-01`); en `TopBar.svelte` se ajustan etiquetas compactas bajo `2xl` para evitar truncar en exceso el nombre del incidente a 1280 px. Ver.

### Multipantalla y Paneles 1 / 2 / 3 (D88–D89, 03-12-2026)

**Criterio de aceptación y verificación.**
- `uv run --no-sync --project server pytest -q`: **314 pasan** (incluye 7 pruebas nuevas en `server/tests/test_multipantalla.py` sobre conteo y eventos inmediatos `pantallas_secundarias` en `Difusor` y flujo SSE, `/api/estado`, `/api/salud`, y CORS local con `--lan`, además de las 2 pruebas de `--escena` y las 305 anteriores). Ver.
- `npm --prefix web run check` (`svelte-check --fail-on-warnings`): 0 errores, 0 advertencias; `npm --prefix web run build`: compila sin errores (`288 modules transformed`). Ver.
- `npm --prefix web run test:e2e`: **40 pasan** (37 existentes P0–P7 + 3 nuevas en `web/tests/multipantalla.spec.ts`): flujo default de 1 pantalla con 20 bomberos sin desplazamiento a `1280×800` y `1180×820` (incluso tras recargar con el chip "Activar sonido"), navegación `Mapa | Cuadrillas | RF`, Panel 2 con tarjetas ordenadas con mayday primero y tarjeta completa en rojo de alarma, colapso automático de `columna-sin-asignar` al quedar vacía con franja receptora, arrastrar y soltar + modal táctil ≥ 48 px, confirmación rápida al mover desde cuadrilla desplegada o al líder (`bitacora`), sincronización viva entre 2 páginas Playwright (`?pantalla=secundaria`), auto-expansión del mapa en Pantalla 1 con anulación manual, vista dividida `>= 1440 px` en Pantalla 2 y retorno automático al modo default al desconectar Pantalla 2. Capturas inspeccionadas visualmente en `web/test-results/capturas/multipantalla/`. Ver.

**Dependencias.**
- Ninguna dependencia nueva en Python (`server/pyproject.toml`, se usa `CORSMiddleware` ya incluido en FastAPI/Starlette y `socket` estándar) ni en npm (`web/package.json`). Ver.

**Decisiones de arquitectura e implementación.**
- **Presencia por SSE sin servidor extra (`D89`):** `Difusor` etiqueta cada suscripción con `pantalla` (`principal` | `secundaria`) según `?pantalla=` en `GET /api/eventos`, expone `pantallas_secundarias` en `/api/estado`, `/api/salud` y `pulso`, y emite `event: pantallas` inmediato cuando cambia el conteo para que Pantalla 1 expanda o vuelva al default al instante sin esperar al pulso. Ver.
- **Modo LAN anticipado (`--lan`):** `lora-beacon --lan` escucha en `0.0.0.0`, imprime las IP locales detectadas y habilita `CORSMiddleware` solo para orígenes `localhost`, `127.0.0.1` y rangos privados (`10.x`, `172.16–31.x`, `192.168.x`), permitiendo probar Tablet + Laptop por WiFi local antes de la APK de P5b. Ver.
- **Preservación de la UX del mapa (`Panel 1`):** `Mapa.svelte`, `PilaMayday.svelte`, `AvisosColumna.svelte`, `TarjetaInspeccion.svelte`, `TarjetaCuadrilla.svelte`, `SelectorIncidente.svelte`, `BarraSimulador.svelte` y `PersonnelPanel.svelte` no se modificaron; `Operational.svelte` solo controla la visibilidad de `<PersonnelPanel>` y dispara `resize` en `window` para reajustar MapLibre al nuevo ancho. Ver.
- **Diseño adaptable por contenedor (`@container`):** en la vista dividida de Pantalla 2 (`Secundaria.svelte`, `>= 1440 px`), usar `@container` en `PanelCuadrillas.svelte` y `PanelRF.svelte` evitó el solapamiento de filas e insignias que provocaban los breakpoints globales (`lg:`/`xl:`) al dividir el ancho. Ver.
- **Audio y alertas en 2 pantallas:** el bucle sonoro de `App.svelte` corre solo cuando `sesion.rolPantalla === 'principal'`; Pantalla 2 mantiene la alerta visual completa (tarjeta roja en Panel 2 y `PilaMayday` cuando está abierto Panel 3 RF, la vista dividida o un mayday sin cuadrilla). Inf. / Ver.
- **Pendiente para cerrar D89 con el usuario:** confirmar la eliminación de la maqueta temporal `docs/maqueta-multipantalla.html`. PV.

### P5b. App de la tablet (03-12-2026, Opción 1)

**Estado y verificación.**
- **Servidor:** `server/lora_beacon/mdns.py` (`AnunciadorMDNS` para `_lorabeacon._tcp.local.` con `AsyncZeroconf` + `urls_lan_servidor`), `server/lora_beacon/api/version.py` (`GET /api/version` con `contrato_b4: 1` y `urls_lan`), montado en `server/lora_beacon/api/rutas.py` e iniciado/cerrado en `ciclo_de_vida` de `server/lora_beacon/main.py` cuando `--lan` está activo (`server/tests/test_p5b_mdns_version.py`, 7 pruebas nuevas incluidas en los **368 passed** de `pytest`). Ver.
- **Interfaz web y capa tablet:** `web/src/lib/plataforma.ts` (detección Capacitor + modo prueba `?cliente=tablet`, URL recordada en `localStorage`, normalización y consulta de `/api/version`), `web/src/lib/components/PanelRF.svelte` (tarjeta `"Conexión de tablet (WiFi local)"` con selector de URL LAN y QR SVG offline), `web/src/lib/components/ModalEscanerQR.svelte` (lector QR offline por cámara), `web/src/lib/components/PantallaConexionTablet.svelte` (descubrimiento mDNS/NSD, QR y entrada manual), `web/src/lib/screens/ActualizarApp.svelte` + `web/src/lib/stores/servidor.svelte.ts` + `web/src/App.svelte` (validación previa de `contrato_b4` y bloqueo `"Actualiza la app de la tablet"` sin abrir SSE). Ver.
- **Proyecto Android Capacitor:** `web/capacitor.config.ts` (`cl.lorabeacon.tablet`, `androidScheme: 'http'`, `cleartext: true`), `web/android/` sincronizado con `npx cap sync android`, `AndroidManifest.xml` (cleartext + permisos LAN, multicast `CHANGE_WIFI_MULTICAST_STATE`, `WAKE_LOCK`, cámara opcional), `LoraBeaconNativoPlugin.java` (keep-awake + descubrimiento mDNS/NSD nativo con `NsdManager`) y `MainActivity.java` (`FLAG_KEEP_SCREEN_ON`, `setMediaPlaybackRequiresUserGesture(false)`, `WebChromeClient.onPermissionRequest`). `web/README.md` y `.gitignore` documentan e ignoran llaves (`*.jks`, `*.keystore`, `keystore.properties`) y binarios (`.apk`, `.aab`). Ver.
- **Pruebas reales corridas tras integrar:** `npm --prefix web run check` (`0 errors and 0 warnings`), `npm --prefix web run build` (`294 modules transformed`) + `npx cap sync android` (OK) y `npm --prefix web run test:e2e` (**44 passed**, incluyendo las pruebas P5b de `/api/version`, QR en Vista RF sin peticiones externas, flujo `?cliente=tablet` y bloqueo por versión incompatible). Ver.
- **Dependencias nuevas:**
  - Python (`server/pyproject.toml`, `server/uv.lock`): `zeroconf>=0.136` (resuelto `0.154.0` + `ifaddr==0.2.0`) para anunciar `_lorabeacon._tcp.local.` sin bloquear el arranque si multicast falla. Ver.
  - Web (`web/package.json`, `web/package-lock.json`): `uqr` (`^0.1.3`) para generar el QR en SVG localmente, `jsqr` (`^1.4.0`) para decodificar QR en canvas sin modelos ML remotos (`SIS-INT-01`), `@capacitor/core` (`^9.0.0`), `@capacitor/android` (`^9.0.0`) y `@capacitor/cli` (`^8.6.3`). Ver.
- **Hallazgos y pendientes:**
  - El plugin nativo propio en Java (`NsdManager` + `FLAG_KEEP_SCREEN_ON` + WebView audio sin gesto) evita plugins de terceros que requieren descargas o servicios externos. Inf.
  - La compilación Gradle de la `.apk` en máquina con Android SDK + JDK 21 y la prueba física en tablet Android con WiFi sin internet quedan **PV**.

### P8a. Ingesta sin hardware (03-12-2026)

**Estado y verificación.**
- **Puerto privado 300 (formato 1; D60–D62):** `server/lora_beacon/ingest/_lorabeacon_pb2.py` (clases protobuf construidas con `google.protobuf` sin `grpcio-tools`) y `server/lora_beacon/ingest/puerto_privado.py` (`interpretar_crudo`, `decodificar` con reglas D60–D62 y `ErrorFormato`, además de `codificar_{latido,mayday,cancelacion,inmovilidad,termica}`). Verificado contra los 20 vectores de `proto/vectores/formato1.json` y pruebas de ida y vuelta en `server/tests/test_p8a_puerto_privado.py`. Ver.
- **Adaptador Meshtastic y gateway virtual:** `server/lora_beacon/ingest/serial_meshtastic.py` (`AdaptadorMeshtastic` para `--serie` y `--tcp`, fábrica inyectable, puente `pypubsub` → asyncio con `loop.call_soon_threadsafe`, normalización de puerto 300 / `POSITION_APP` / `TELEMETRY_APP`, reconexión y detección de corte `SIS-INT-03`) y `scripts/gateway_virtual.py` (servidor TCP asyncio con tráfico de los equipos del inventario, `--aceleracion`, `--ciclo-mayday` y `--nodo-desconocido`). Ver.
- **Saludo `TCPInterface` (`meshtastic` 2.7.11):** verificado contra el código de la librería instalada y probado en vivo en `server/tests/test_p8a_ingesta_virtual.py`: `TCPInterface.waitForConfig()` espera tramas con encabezado `0x94 0xC3` + largo big-endian de 2 bytes y responde a `want_config_id` con `my_info`, `metadata`, `node_info`, `config`, `channel` y `config_complete_id`, además de `heartbeat`. En la prueba acelerada (equivalente a 30 min simulados con 10 wearables, 2 repetidores y gateway), el cliente `TCPInterface` real recibió todos los paquetes sin perder eventos y detectó corte y reconexión conservando la BD intacta. Ver.
- **Inventario (`D27`, `D72`, `D79`):** `config/nodos/inventario.csv` (`LB-GW-01`, `LB-RP-01`, `LB-RP-02`, `LB-01`–`LB-10` con `node_id` deterministas ficticios) y `server/lora_beacon/ingest/inventario.py` (`importar_inventario` transaccional, idempotente y con registro en `nodo_historial` al cambiar `node_id`). Al arrancar sin `--demo`, `main.py` importa `config/nodos/inventario.csv` si existe (o la ruta de `--inventario`). Ver.
- **CLI e indicador `"DATOS SIMULADOS"` (`D79`, `SIS-SEG-01`):** `server/lora_beacon/main.py` (`--serie`, `--tcp`, `--tcp-simulado`, `--inventario`, `--datos-simulados`) y `server/lora_beacon/api/rutas.py` (`datos_simulados` en `Contexto` y `GET /api/estado`). En la interfaz web (`web/src/lib/api/tipos.ts`, `servidor.svelte.ts`, `Operational.svelte`, `TopBar.svelte`, `Prelink.svelte`), cuando `datos_simulados` es verdadero sin `--demo` (`--tcp-simulado`), se muestra el chip `"DATOS SIMULADOS"` en el mapa, en `TopBar` y en Enlace Previo, manteniendo `<BarraSimulador>` y `/api/demo/*` exclusivos de `--demo` (`A18`). Ver.
- **Pruebas reales corridas tras integrar:** `uv run --no-sync --project server pytest -q` (**368 passed in 67.93s**) y `npm --prefix web run test:e2e` (**44 passed**, incluye `test_p8a_datos_simulados_sin_demo_muestra_chip_sin_barra_simulador`). Ver.
- **Dependencias nuevas:** ninguna en Python ni en npm (`google.protobuf` ya venía con `meshtastic` 2.7.11). Ver.

### P9. Conciliación (abierta el 18-12-2026, D120)

- **Desviación de orden:** entre el 03-12 y el 16-12 se implementaron D90–D102 sin fase en este plan (commits `ac3ab61` a `f8d7de6`), contra la regla "una fase por sesión". Se registran en P9 por D120.
- **Origen de las tareas:** informe de reconciliación del 17-12-2026 (75 hallazgos `C-###`, guardado fuera del repo) y decisiones D103–D124.
- **Fuera de P9:** lo de firmware y hardware (lista abajo) va a `docs/plan-firmware.md` y a la ficha Rev A.
- **Lista para firmware y hardware (no va en P9):**

| Tema | Decisión | Dónde |
|---|---|---|
| Mayday fuera del botón de Meshtastic; prueba "sostener 10 s no apaga" | D103 | FW3 |
| Aviso "apagado térmico" antes del corte del fusible | D118, D125, D126 | Hecho el 26-12 en Formato 3 (servidor, web y firmware sin probar en banco) |
| Latido marcado como infraestructura en el repetidor; gateway sin Latido por radio | D123 | Modo por rol hecho el 26-12; selector y USB de datos siguen en FW5 |
| Clave por defecto y rol CLIENT al flashear (C-030) | D1, D19, D98 | FW1 |
| Gateway aprendido sin clave pública (C-031) | D100 | FW3 |
| Flash < 75 % sin verificación en CI (C-032) | D100 | FW2 |
| `position_broadcast_secs = 0` no apaga POSITION_APP (C-033) | D99 | FW1 |
| ROUTER con ALL solo garantizado por el script (C-034) | D98 | FW5 |
| Interruptor IP67 en la batería; batería cilíndrica con fusible; cuna nueva | D103, D118 | Ficha Rev A, BOM, CAD |
| Carcasa propia: IP67, golpes, calor < 10 s, probada antes de uso real | D108 | T5.2 y su protocolo de ensayo |
| 10 nodos Rev A; recalcular presupuesto Etapa 1 | D132 (reemplaza D121) | Presupuesto y BOM |
| README del CAD y BOM con la carcasa post-DFM, sin PETG (C-038) | D102 | `hardware/rev-a/` |

- **P9a (21-12-2026, B-0004):**
  - Los maydays dañados (D112) se guardan solo en memoria del procesador, no en la tabla `evento`: se pierden si el servidor se reinicia. El operador los descarta desde la barra de avisos (queda en la bitácora).
  - El banner "contabilidad detenida" (D104) aparece unos 3 s después de que el procesador deja de avanzar, más lo que tarde el siguiente pulso SSE (2 s).
  - Una copia de mayday que llega después de "Emergencia superada" no se reconfirma (D111 pide confirmar copias de alarmas abiertas).
  - D126 (apagado térmico en la prioridad de estados) queda fuera de P9a: necesita el paquete nuevo del protocolo (D125). Pasa a P9d o a FW.
  - Un evento que falla 30 veces seguidas se descarta para no bloquear la cola (contador en `/api/salud`); los datos inválidos se descartan al primer intento.

- **P9b (21-12-2026, B-0005):**
  - `--exportar-anonimo` y `--parear-anonimo` exigen `--llave RUTA` fuera de la carpeta del paquete; el reporte nominal pareado queda junto a la llave. De la bitácora solo pasan ids (los de bombero como `VOL-xxx`) y los códigos `motivo`, `tipo`, `estado`, `modo` y `confirmado_por`; todo lo demás se descarta (`D106`).
  - `purgar` no borra alarmas sin incidente que sigan abiertas, ni las entradas de bitácora sin incidente (son acciones, no tráfico recibido). El servidor toma un candado de archivo `<bd>.servidor.lock` mientras corre; `purgar` se niega si lo encuentra tomado.
  - Con `--lan`, CORS queda en localhost, `capacitor://localhost` y el `.local` propio. La tablet que abre la interfaz desde el navegador usa el mismo origen del servidor, así que no necesita CORS.
  - `/api/version` entrega el token sin pedirlo solo a clientes locales sin `Origin` o con un origen permitido (`D113`).
  - D115: los nombres del padrón de ejemplo pasan a "Voluntario 01…24" en el CSV, el `.xlsx`, `cuerpo_xlsx.py` y las pruebas. El escenario de la maqueta (`escenario_maqueta.py`, "P. Rojas", "J. Soto"…) no se tocó: sus nombres son de la maqueta, aunque algunos apellidos coinciden con los del padrón. La reescritura del historial sigue pendiente (la hace Diego).

- **P9c (22-12-2026, B-0007):**
  - D119: los contadores se ven desde 800 px (tablet vertical), compactos bajo 1280 px. Bajo 800 px no caben junto al aviso de modo sombra sin recortarlo, y el aviso manda (A2).
  - C-023: si solo quedan Pantallas 1 conectadas al llegar al tope, sale la más antigua; nunca queda una conexión nueva sin atender.
  - C-041: `@capacitor/cli` 9 pide Node ≥ 24; el CI usa Node 22 (no corre el CLI). `npm audit` sigue con 5 altas por `plist` (solo iOS, desarrollo). `cap sync` agregó `network_security_config.xml`; gradle y `assembleRelease` no se probaron aquí.
  - C-059: las BD de la demo y del simulador siguen en `data/`; solo las de Playwright van a la carpeta temporal.

- **P9d (23-12-2026, B-0008):**
  - D123: se interpreta que el gateway no emite latido **periódico** por radio. El anuncio al abrir el incidente (`anunciar_gateway`, D99 y SW-INT-04) sigue saliendo una vez, porque así los wearables aprenden la clave del gateway; el simulador y el gateway virtual hacen lo mismo. Las métricas del gateway llegan por USB cada 15 s.
  - D123 en el firmware (latido de infraestructura del repetidor, gateway sin latido periódico) queda para FW5, como dice la tabla de arriba. D126 (apagado térmico en la prioridad de estados) tampoco entra: necesita el paquete nuevo de D125 y pasa a FW.
  - D122: `T_mín` = 20 bomberos × 3 saltos × 0,095 s / U_canal 25 % ≈ 23 s con ShortSlow (antes 43 s con MediumFast). Uso del canal 3,2 % con 1 salto y 9,5 % con 3. Margen a 1 km ≈ 35 dB (135 dB tolerados con MediumFast menos ~2,5 dB por bajar a SF8, menos 91,7 dB de espacio libre y 5 dB de M_desv); inferido, se mide en T2.1.
  - D114: el límite de EIRP sale solo de `parametros.toml [radio].eirp_max_dbm`; se quitó `modo_normativo_eirp` de `parametros.toml` (nadie lo leía). `--permisivo-eirp` en repetidor o gateway da error.
  - C-024: `docs/api/sse-eventos.md` se reescribió desde el código; `test_c024_contrato_sse.py` compara sus tablas de eventos y entidades con lo que publica la demo.
  - C-025: `conftest.py` fija `TZ=America/Santiago` (en Windows no existe `tzset`: ahí manda la zona del PC) y la prueba de `git check-ignore` se omite fuera de un repo. Con `TZ=UTC` y sin `.git`: 428 OK, 2 omitidas.
  - C-045: las referencias al "Anexo F de la ERS del repositorio" y a las revisiones de la ERS de Claude se cambiaron por la base Decisiones de Notion; los registros históricos de cada fase se conservan.
