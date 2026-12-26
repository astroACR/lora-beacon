# Contrato de Tiempo Real (SSE) — Anexo B4

Este documento especifica el canal Server-Sent Events (`GET /api/eventos`) entre `server/` y los clientes (`web/` en navegador de laptop y APK Capacitor en tablet Android). El contrato REST completo se exporta en [openapi.json](openapi.json).

---

## 1. Conexión, token LAN (`D101`, `D113`) y versión

1. Antes de operar, el cliente consulta `GET /api/version` y compara `contrato_b4` con la versión que soporta (`D40`). Si difieren, bloquea la operación con "Actualiza la app de la tablet".
2. Sin `--lan`, el servidor escucha solo en `localhost` y no pide token (`D14`). Con `--lan`, toda `/api/*` (salvo `GET /api/version`) y `/mapas/*` piden el token `data/token_pm.local`, también desde el laptop (`D113`): cabecera `X-Token-PM` o `?token_pm=`. El laptop lo recibe de `/api/version`; la tablet, del QR de la vista RF. Se rota con `POST /api/token-pm/rotar`, que cierra los SSE abiertos con el token anterior.
3. El cliente abre `EventSource` contra `GET /api/eventos?pantalla=principal` o `?pantalla=secundaria` (`D89`), con `&token_pm=` cuando hace falta.
4. Al reconectar, `EventSource` envía `Last-Event-ID: <instancia>:<seq>` (también vale `?desde=<instancia>:<seq>`).
5. El servidor admite hasta 32 conexiones. Al llegar al tope sale la secundaria más antigua; una principal solo si no queda ninguna secundaria (C-023). La conexión desalojada se reconecta y recibe lo pendiente o la foto.

---

## 2. Eventos

El flujo parte con `retry: 1000` (el navegador reintenta al segundo). `foto` y `cambios` llevan `id: <instancia>:<seq>`; `pulso` y `pantallas` no. `<instancia>` son 8 caracteres hexadecimales que cambian en cada arranque del servidor: con otra instancia, o con un `seq` que ya salió del historial (2000 mensajes), el servidor manda una `foto` completa.

Todas las horas son texto ISO-8601 con la zona del laptop (por ejemplo `2026-11-30T11:20:00.000-03:00`), nunca edades: el cliente calcula la edad contra `ahora`.

| Evento | Campos | Cuándo y qué hace el cliente |
| --- | --- | --- |
| `foto` | `seq`, `instancia`, `ahora`, `entidades` | Al conectar sin `Last-Event-ID` o cuando no hay historial que reenviar. Reemplaza todas las entidades. |
| `cambios` | `seq`, `instancia`, `ahora`, `upsert`, `quitar` | Ante cada cambio. Aplica `upsert` (clave → entidad completa) y borra las claves de `quitar`. |
| `pulso` | `seq`, `instancia`, `salud`, `pantallas_secundarias` | Cada `[servidor].pulso_sse_s` (2 s) aunque no haya cambios. Reinicia el temporizador de desconexión (`SIS-INT-04`). |
| `pantallas` | `pantallas_secundarias`, `clientes_sse` | Al conectarse o irse una pantalla secundaria (`D89`). |

`salud` del pulso: `ahora`, `fuente`, `conectado`, `desde`, `segundos_sin_enlace`, `ultimo_paquete`, `segundos_desde_ultimo_paquete`, `procesador` (`D104`) y `paquetes_descartados` (`D112`).

---

## 3. Entidades

Cada entidad trae `tipo`. La tabla la verifica `server/tests/test_c024_contrato_sse.py` contra lo que envía el servidor: si cambia un campo, la prueba falla hasta actualizar este documento.

| Clave | Campos | Qué es |
| --- | --- | --- |
| `incidente` | `id`, `inicio`, `modo_sombra`, `nombre`, `t_rastro`, `t_zona_min`, `tipo`, `tipo_incidente` | Incidente abierto; la clave no está si no hay uno. |
| `salud` | `conectado`, `desde`, `fuente`, `tipo` | Enlace gateway–servidor (SIS-INT-03). `fuente`: `simulador`, `serie`, `tcp` o nulo. |
| `pm` | `dispositivo_gateway`, `fuente`, `perfil`, `posicion`, `posicion_gateway`, `tipo`, `ts` | Puesto de Mando: marcado a mano o la posición del gateway (D76, D88). |
| `clima` | `fuente`, `humedad_pct`, `id`, `incidente_id`, `observacion`, `perfil`, `temp_c`, `tipo`, `ts_lectura`, `ts_registro`, `viento_dir`, `viento_kmh` | Última lectura meteorológica manual (D35). |
| `bombero:<id>` | `air_util_tx`, `alerta_t_zona`, `alimentacion_externa`, `ambito_mando`, `asignado_desde`, `avisos_enlace`, `bat_pct`, `bombero_id`, `caracterizado`, `channel_utilization`, `codigo_oficial`, `compania_color`, `compania_id`, `compania_nombre`, `compania_nombre_corto`, `conflicto_servicio`, `cuadrilla_id`, `desplegado_desde`, `dispositivo_id`, `especialidades`, `estado`, `estado_local`, `hops`, `hora_llegada`, `inmovil_desde`, `insignias`, `lider`, `modo`, `node_id`, `node_id_texto`, `nombre`, `numero_servicio`, `orden`, `orden_mando`, `origen_caracterizacion`, `posicion`, `primer_contacto`, `rango`, `reinicio_sugerencia`, `rssi`, `snr`, `temp_ambiente_c`, `temp_c`, `tiene_clave_gw`, `tipo`, `ultimo_contacto` | Voluntario del incidente, con o sin equipo. `estado` sigue la prioridad de D43, o `sin_equipo` (D93). La batería llega en el latido (D99). |
| `cuadrilla:<id>` | `alerta_t_zona`, `con_wearable`, `desplegada_desde`, `dotacion_total`, `id`, `lider_bombero_id`, `miembros`, `nombre`, `orden`, `sin_nominar`, `sin_tracking_rf`, `sin_wearable`, `tarea`, `tipo`, `unidad_sci` | Cuadrilla operativa (D93). |
| `alarma:<id>` | `ack_por`, `bombero_id`, `cancelado_por`, `cuadrilla`, `cuadrilla_dotacion`, `cuadrilla_sin_wearable`, `desenlazado`, `dispositivo_id`, `estado`, `id`, `incidente_id`, `mayday_id`, `node_id`, `node_id_texto`, `nombre`, `posible_reinicio_nodo`, `posicion`, `tipo`, `ts_ack`, `ts_cancelacion`, `ts_inicio`, `ultimo_usuario` | Mayday abierto: `estado` es `activa`, `reconocida` o `cancelada`. |
| `mayday_danado:<node_id>` | `dispositivo_id`, `node_id`, `node_id_texto`, `nombre`, `tipo`, `ts` | Mayday que llegó dañado o sin id (D112). Aviso en la barra, no alarma. |
| `infra:<dispositivo_id>` | `air_util_tx`, `ajeno`, `alimentacion_externa`, `bat_pct`, `channel_utilization`, `dispositivo_id`, `estado`, `estado_local`, `hops`, `inmovil_desde`, `insignias`, `modo`, `node_id`, `node_id_texto`, `pistas`, `posicion`, `posicion_fuente`, `posicion_gnss`, `primer_contacto`, `rssi`, `snr`, `temp_ambiente_c`, `temp_c`, `tiene_clave_gw`, `tipo`, `tipo_dispositivo`, `ultimo_contacto` | Gateway o repetidor. El repetidor informa su batería en el latido; el gateway, por USB (D123). |
| `sin_enlazar:<dispositivo_id>` | `air_util_tx`, `ajeno`, `alimentacion_externa`, `bat_pct`, `channel_utilization`, `dispositivo_id`, `estado`, `estado_local`, `hops`, `inmovil_desde`, `insignias`, `modo`, `node_id`, `node_id_texto`, `pistas`, `posicion`, `primer_contacto`, `rssi`, `snr`, `temp_ambiente_c`, `temp_c`, `tiene_clave_gw`, `tipo`, `tipo_dispositivo`, `ultimo_contacto` | Equipo registrado que transmite sin estar asignado a un bombero. |
| `no_identificado:<node_id>` | `air_util_tx`, `ajeno`, `alimentacion_externa`, `bat_pct`, `channel_utilization`, `dispositivo_id`, `estado`, `estado_local`, `hops`, `inmovil_desde`, `insignias`, `modo`, `node_id`, `node_id_texto`, `pistas`, `posicion`, `primer_contacto`, `rssi`, `snr`, `temp_ambiente_c`, `temp_c`, `tiene_clave_gw`, `tipo`, `tipo_dispositivo`, `ultimo_contacto` | Nodo que no está en el inventario (D47, D77), con pistas y la marca `ajeno`. |

---

## 4. Detección de pérdida de servidor (`SIS-INT-04`)

- El servidor garantiza al menos un evento (`pulso`, `cambios` o `foto`) cada `pulso_sse_s` (máximo `2 s`).
- Si el cliente pasa **> 5 s** sin recibir eventos o recibe error de red, muestra el aviso persistente `"Sin conexión con el servidor · hace X s"` y marca los datos visibles en pantalla como antiguos, sin borrarlos.
- Al restablecerse el SSE, el cliente recibe los cambios pendientes o una `foto` fresca y limpia el aviso automáticamente.
