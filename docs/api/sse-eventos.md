# Contrato de Tiempo Real (SSE) — Anexo B4

Este documento especifica el canal Server-Sent Events (`GET /api/eventos`) entre `server/` y los clientes (`web/` en navegador de laptop y APK Capacitor en tablet Android). El contrato REST completo se exporta en [openapi.json](openapi.json).

---

## 1. Conexión, autenticación LAN (`D101`) y negociación de versión

1. Antes de operar, la app de la tablet consulta `GET /api/version` y compara `contrato_b4` contra la versión soportada por el cliente (`D40`). Si difieren, bloquea la operación con `"Actualiza la app de la tablet"`.
2. Desde la laptop del PM (`localhost` / `127.0.0.1`), todas las rutas funcionan sin token (`D14`); cuando el servidor corre con `--lan`, las peticiones remotas a `/api/*` (salvo `GET /api/version`) requieren el token persistente `data/token_pm.local` en la cabecera `X-Token-PM` o query `?token_pm=` escaneado desde el QR de `PanelRF` (y rotable vía `POST /api/token-pm/rotar`).
3. El cliente abre `EventSource` contra:
   - `GET /api/eventos?pantalla=principal` (CI / Ayudante / Operador RF; con `&token_pm=...` en clientes LAN)
   - `GET /api/eventos?pantalla=secundaria` (Paneles 2 o 3 en modo multipantalla, `D89`)
4. En reconexiones automáticas, `EventSource` envía la cabecera `Last-Event-ID: <instancia>:<seq>` (también se admite `?desde=<instancia>:<seq>`).

---

## 2. Tipos de eventos emitidos

Cada evento lleva `id: <instancia>:<seq>` (salvo `pulso` y `pantallas`). `<instancia>` es un UUID por arranque del servidor; si cambia tras un reinicio de la laptop, el servidor descarta el `Last-Event-ID` antiguo y emite una `foto` completa.

| Evento (`event:`) | Cuándo se emite | Payload JSON (resumen) | Acción en el cliente |
|---|---|---|---|
| `foto` | Al conectar sin `Last-Event-ID`, cuando `<instancia>` cambió, o cuando el `seq` solicitado salió del buffer de historial | `{ "instancia": str, "seq": int, "ahora": ISO8601, "parametros": {...}, "pantallas_secundarias": int, "entidades": { "<clave>": {...} } }` | Reemplaza el mapa local de entidades completo |
| `cambios` | Ante cualquier cambio de estado, paquete procesado o mutación REST | `{ "instancia": str, "seq": int, "ahora": ISO8601, "upsert": { "<clave>": {...} }, "quitar": ["<clave>", ...] }` | Aplica `upsert` y elimina claves en `quitar` |
| `pulso` | Cada `[servidor].pulso_sse_s` (defecto: `2 s`) aunque no haya cambios | `{ "ahora": ISO8601 }` | Reinicia el temporizador de desconexión (`SIS-INT-04`) y sincroniza el reloj local |
| `pantallas` | Al conectar o desconectar una pantalla secundaria (`D89`) | `{ "pantallas_secundarias": int }` | Actualiza indicador de multipantalla en barra superior |

---

## 3. Claves del mapa `entidades`

Las entidades llevan marcas de tiempo ISO-8601 UTC (`ts_*`), nunca edades precalculadas; el cliente calcula las edades contra `ahora`.

| Prefijo de clave | Contenido |
|---|---|
| `incidente` | Incidente activo (o ausente si no hay uno abierto): `id`, `nombre`, `tipo`, `modo_sombra`, `t_zona_min`, `t_rastro`, `abierto_en` |
| `salud` | Estado del enlace gateway–servidor (`conectado`, `ultimo_paquete_en`, `segundos_sin_paquete`, `modo_demo`), `procesador` (`activo`, `pendientes`, `errores`, `reinicios`, `descartados_bd`, `ultimo_error`; `D104`) y `paquetes_descartados` (`D112`) |
| `bombero:<id>` | Voluntario/nodo desplegado o en PM: `estado` (prioridad `D43` o `sin_equipo` si `dispositivo_id` es `null` por `D93`), `insignias`, `caracterizado`, `numero_servicio`, `compania_id`, `rango`, `codigo_oficial`, `orden_mando`, `ambito_mando`, `especialidades`, `posicion` (lat/lon/UTM), `ultimo_contacto`, `desplegado_desde`, `avisos_enlace` |
| `cuadrilla:<id>` | Cuadrilla operativa: `nombre`, `tarea`, `lider_bombero_id`, `orden`, `desplegada_desde`, `miembros`, `sin_nominar`, `con_wearable`, `sin_wearable`, `dotacion_total`, `sin_tracking_rf` (`D93`) |
| `alarma:<id>` | Alarma Mayday: `estado` (`activa`, `reconocida`, `cancelada`), `mayday_id`, `node_id`, `bombero_id`, `posicion`, `ts_inicio`, `posible_reinicio_nodo` (`D100`), `cuadrilla_dotacion`, `cuadrilla_sin_wearable` (`D93`) |
| `mayday_danado:<node_id>` | Mayday que llegó dañado o sin id (`D112`): `node_id`, `node_id_texto`, `dispositivo_id`, `nombre`, `ts`. Es aviso en la barra, no alarma |
| `sin_enlazar:<node_id>` | Equipo registrado que transmite sin asignación |
| `no_identificado:<node_id>` | Nodo no registrado en `dispositivo` (`D47`/`D77`), con pista automática y marca `ajeno` |
| `infra:<id>` | Gateway o repetidor: `modo`, `bateria`, `alimentacion_externa`, `channel_utilization`, `air_util_tx`, `pos` |
| `clima` | Última lectura meteorológica manual del PM (`D35`) |
| `pm` | Posición del Puesto de Mando (`D76`/`D88`) |

---

## 4. Detección de pérdida de servidor (`SIS-INT-04`)

- El servidor garantiza al menos un evento (`pulso`, `cambios` o `foto`) cada `pulso_sse_s` (máximo `2 s`).
- Si el cliente pasa **> 5 s** sin recibir eventos o recibe error de red, muestra el aviso persistente `"Sin conexión con el servidor · hace X s"` y marca los datos visibles en pantalla como antiguos, sin borrarlos.
- Al restablecerse el SSE, el cliente recibe los cambios pendientes o una `foto` fresca y limpia el aviso automáticamente.
