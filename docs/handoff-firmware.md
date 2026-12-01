# Traspaso al chat de firmware: qué espera el servidor del CI de los nodos

Versión 0.1, 01-12-2026. Para el chat de firmware de LoRa Beacon (T1.1, T1.6). Lo escribe el lado del servidor y la interfaz del CI (plan del prototipo, fases P0–P8) para que el firmware conozca todas las decisiones y matices que lo afectan sin leer el código.

**Jerarquía.** Manda la ERS viva (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD). Las decisiones D47–D50 están aprobadas por el autor pero aún no llegan a la exportación: están en `docs/cambios-ers-d47-d50.md`. Si este documento difiere de la ERS, manda la ERS; avísale al autor.
**Confianza:** Ver. verificado con fuente, Inf. inferencia, PV por verificar.

## 1. Lo esencial

1. Base: Meshtastic **2.7.26** (D21), región **ANZ**, preset **MediumFast** fijo (D19), **canal privado** con clave propia (nunca el canal por defecto), **EIRP ≤ 27 dBm** (SUBTEL). La clave del canal no va al repositorio.
2. Identidad: la **etiqueta impresa** en la carcasa es la identidad del equipo. El node_id de Meshtastic es un dato que cambia y el servidor lo guarda con historial (D27).
3. El servidor **acepta cualquier paquete del canal**, aunque venga de un node_id que no conoce, y entrega sus alertas, incluido el mayday. El CI identifica después qué equipo es (D47). Un node_id que cambia en operación no pierde datos, pero obliga al CI a identificarlo a mano: conviene que no cambie.
4. **Mayday**: mensaje directo al gateway con `want_ack` más difusión de respaldo en el canal privado (D28). Lleva un **id aleatorio de 32 bits por activación**, el mismo en todas sus copias y en su cancelación (**D50, nuevo**).
5. **Cancelación**: una nueva pulsación de T_cancel = 5 s, aceptada solo pasados T_bloqueo = 5 s desde la activación y después de soltar el botón; también vale tras el reconocimiento. Va por el mismo camino que el mayday y repite su id (D31, SIS-UI-06, SW-CON-05).
6. El servidor marca **SIN REPORTE** a un wearable tras 2 × T_latido + 15 s = **135 s** sin ningún paquete (D42). Cualquier paquete renueva el último contacto.
7. **Pendientes que bloquean la ingesta real (P8):** el número del puerto privado, el formato binario de cada mensaje propio y el formato del latido.

## 2. Decisiones que afectan al firmware

| ID | Qué fija | Qué implica para el firmware |
|---|---|---|
| D19 | MediumFast en V1, con o sin repetidores. ShortFast solo se compara en T2.1 | No cambiar de preset en operación |
| D21 | Meshtastic 2.7.26; se evalúa 2.8 antes de G1 | En 2.8 el número de nodo se deriva de la clave pública y cambia al actualizar (ver D27 y D47) |
| D27 | Etiqueta impresa como identidad; historial de node_id; el gateway anuncia su node_id y su clave pública al abrir el incidente | El wearable aprende el node_id y la clave del gateway de ese anuncio (SW-INT-04) |
| D28 | Mayday directo con confirmación de extremo a extremo más difusión de respaldo; al asignar se comprueba que el wearable tenga la clave del gateway (SW-INT-03) | Sin la clave pública del gateway, el mensaje directo falla: la difusión es el respaldo. Pendiente en H.1: probarlo en banco |
| D31 | Ciclo del mayday: cancelación con T_cancel tras T_bloqueo, también después del reconocimiento; el cierre lo hace la tablet con "Confirmado por" | El wearable solo cancela; no hay "cierre" desde el nodo |
| D37 | Selector de 2 posiciones: nodo (wearable) e infraestructura. En infraestructura es **gateway solo con conexión USB de datos** al servidor local y **repetidor** si no la tiene | La sola alimentación por USB (por ejemplo, en el carro) **no** debe activar el modo gateway (Inf.). El modo se informa en cada latido (SW-INT-01) |
| D46 | Posición del PM y de los repetidores: del GNSS del nodo en modo infraestructura si el firmware la emite; si no, la marca a mano el operador de RF | **Pregunta abierta:** ¿el nodo en infraestructura emite su posición GNSS? |
| D47 (nueva) | Paquete de un node_id no registrado: se guarda, sus alertas llegan a la interfaz y el CI lo identifica | Ningún paquete se pierde por un problema de registro; ver el protocolo en `docs/protocolo-nodo-no-identificado.md` |
| D48 (nueva) | Un mayday sin incidente abierto se acepta y se gestiona igual | El wearable no necesita saber si hay un incidente abierto para enviar un mayday |
| D49 (nueva) | No se cierra un incidente con maydays sin cerrar | Solo afecta a la interfaz |
| D50 (nueva) | Id aleatorio de 32 bits por activación; el servidor aplica cuatro reglas (sección 4) | Ver la sección 4: es el cambio principal para el firmware |

## 3. Mensajes (Anexo B2) y qué hace el servidor con cada uno

| Mensaje | Transporte | Campos mínimos | Cuándo | Qué hace el servidor |
|---|---|---|---|---|
| Posición | POSITION_APP (estándar) | lat, lon, alt, hora del fix | Al moverse más de D_mov = 12 m, respetando T_mín ≈ 43 s; quieto, cada T_reposo = 300 s (SIS-UBI-01) | Guarda lat/lon (WGS-84); la interfaz muestra UTM. Renueva el último contacto. La antigüedad de la posición se muestra aparte del estado |
| Telemetría | TELEMETRY_APP, DeviceMetrics (estándar) | batería, voltaje, uso del canal, tiempo en aire, temperatura | Cada T_tel: 300 s en el wearable y 600 s en el repetidor (PV) | Batería bajo B_baja = 20 % → "batería baja" (SIS-CON-07). `channel_utilization` y `air_util_tx` se comparan con U_canal = 25 % (SIS-RAD-03). Ver las preguntas 5 y 6 de la sección 9 |
| Latido | Puerto privado | modo, estado local, contador | Cada T_latido = 60 s | Renueva el último contacto; muestra el modo del nodo (SIS-CON-08); el estado local termina la inmovilidad (regla E4). **Formato pendiente** (sección 6) |
| Mayday | Puerto privado; directo al gateway con want_ack + difusión de respaldo (D28) | **mayday_id (uint32 aleatorio, D50)**, hora, última posición conocida | Al activar con T_mayday = 2 s sostenidos. Meshtastic reintenta (la ERS dice "hasta 5 envíos") y luego el firmware repite cada T_latido hasta la confirmación | Alarma prioritaria con nombre, cuadrilla y última posición en < 10 s de extremo a extremo (SIS-CON-02). Reglas de D50 |
| Confirmación de mayday | ACK nativo de Meshtastic, de extremo a extremo | id del paquete | Al recibirlo el gateway | El firmware avisa al bombero por vibración o tono (SW-CON-02) |
| Cancelación de mayday | Puerto privado, mismo camino que el mayday (D28) | **mayday_id de la activación que cancela**, hora | Al aceptar la pulsación de T_cancel (SIS-UI-06) | "Cancelado por bombero", visible hasta que el CI lo cierra (SIS-CON-10, D31) |
| Inmovilidad | Puerto privado | hora de inicio | Al cumplirse T_inmóvil = 150 s sin movimiento (acelerómetro, SW-CON-01) | Estado "inmóvil" (SIS-CON-03) |
| Alerta térmica | Puerto privado | temperatura | Al superar U_term = 60 °C (temperatura interna) | Alerta térmica del bombero (SIS-CON-06) |

**De cada paquete, el servidor guarda** (SIS-DAT-03, tabla `evento`): node_id de origen (`from`), hora de recepción local del servidor (`ts_rx`), hora de envío que informe el nodo (`ts_tx`), RSSI y SNR de la recepción en el gateway, y saltos = `hop_start − hop_limit`. Inf.: `hop_start` viaja en el paquete desde Meshtastic 2.3; confírmalo para 2.7.26. Para medir H1 y la latencia del mayday, **conviene que cada mensaje propio lleve la hora de envío** (UTC, en segundos o mejor).

**Prioridad del estado que se muestra** (D43): mayday > cancelado por bombero > inmóvil > térmica > sin reporte > batería baja > OK.

## 4. Mayday y cancelación en detalle (D28, D31, D50)

**Id del mayday (D50, aprobado el 01-12).**
- Entero de **32 bits sin signo, aleatorio**, generado en el wearable **en cada activación**.
- **El mismo id** en todas las copias de esa activación: reintentos de Meshtastic, repeticiones cada T_latido y difusión de respaldo. Nunca uno nuevo por repetición.
- **La cancelación repite el id** de la activación que cancela.
- Una activación nueva (después de una cancelación, por ejemplo) lleva **un id nuevo**.
- Fuente de aleatoriedad: el generador por hardware del nRF52840 (RNG) o el `random()` de Meshtastic si ya lo siembra con él (Inf.; verificar). No sirve una semilla fija: dos wearables encendidos a la vez no deben generar la misma secuencia.
- Se descartaron dos alternativas: un contador por equipo (repite ids si el equipo se reinicia sin guardarlo en flash) y la hora GNSS de la activación (falla sin fix o sin hora válida).

**Las cuatro reglas del servidor**, para que el firmware sepa que repetir es seguro. Un mayday se identifica por (node_id, mayday_id):
1. **Mayday con clave nueva:** alarma nueva.
2. **Mayday con clave conocida:** es una copia. Queda registrada (sirve para medir la latencia y la entrega), pero no crea otra alarma y **no reabre** una alarma ya cerrada.
3. **Cancelación con clave conocida:** cancela esa alarma **y ninguna otra**. Si ya estaba cerrada, no cambia nada. Así, una copia atrasada de la cancelación del mayday A nunca cancela el mayday B que el mismo bombero activó después.
4. **Cancelación de un mayday que nunca llegó:** crea la alarma directamente como "cancelada por bombero", porque hubo un mayday aunque se perdiera, y el CI la cierra con "Confirmado por" (D31).

**Línea de tiempo en el wearable** (SIS-UI-04, SIS-UI-06, SW-CON-02, SW-CON-05):
1. El bombero sostiene el botón T_mayday = 2 s → se genera el mayday_id, se envía el mayday (directo con want_ack + difusión) y se avisa "mayday enviado".
2. Llega el ACK de extremo a extremo → se avisa al bombero por vibración o tono. Si no llega tras los reintentos de Meshtastic, el firmware repite cada T_latido hasta recibirlo.
3. La pulsación que activó el mayday **no lo cancela**, aunque dure más de T_cancel.
4. Pasado T_bloqueo = 5 s desde la activación y **después de soltar el botón**, una nueva pulsación sostenida de T_cancel = 5 s cancela. Vale también si el mayday ya fue reconocido en la tablet.
5. Al cancelar: deja de repetir el mayday y envía la cancelación por el mismo camino (directo con want_ack + difusión), con el mismo mayday_id.

**Sugerencias para decidir en este chat** (Inf.):
- Que la cancelación lleve también la **última posición conocida**: si el mayday nunca llegó (regla 4), es la única posición que verá el CI.
- Que el estado del mayday activo (id y si ya fue cancelado) **sobreviva a un reinicio** del wearable. Si no sobrevive, un reinicio en mitad de un mayday deja de repetirlo sin que el bombero lo sepa. Ver la pregunta 7.

## 5. Identidad, node_id y nodos no identificados (D27, D47)

- El servidor busca el equipo por el node_id de cada paquete. Si el node_id no está registrado, guarda el paquete igual y el CI lo identifica como un equipo registrado cuyo node_id cambió o como uno nuevo. Las causas probables y el procedimiento están en `docs/protocolo-nodo-no-identificado.md`.
- Lo que el firmware puede hacer para que esto pase poco:
  - Mantener el node_id estable en operación. En 2.7 depende del hardware (Inf.); en 2.8 se deriva de la clave pública (D21).
  - Reproducir la configuración de cada nodo desde un archivo versionado (SIS-MNT-02), con la etiqueta impresa asociada a su node_id, para dar de alta los equipos en el servidor antes de salir.
  - Si se actualiza el firmware, anotar el node_id nuevo de cada etiqueta antes de volver a operar.

## 6. Latido: lo que el servidor necesita (formato pendiente)

El formato del latido es la pregunta 8 del plan del prototipo y la regla E4 del motor. Bloquea P8, no el simulador, que usa un formato provisorio. Campos que el servidor necesita:

| Campo | Para qué | Requisito |
|---|---|---|
| Modo informado: wearable, repetidor o gateway | Mostrar el modo de cada nodo; el modo de infraestructura se deduce de la conexión USB de datos (D37) | SIS-CON-08, SW-INT-01 |
| Estado local: en movimiento o quieto (y, si existe, inmóvil) | Terminar la inmovilidad (E4: se termina cuando el latido informa movimiento o llega una posición a más de D_mov) | SIS-CON-03, E4 |
| Contador | Detectar latidos perdidos y medir la entrega | SIS-DAT-03, H1 |
| ¿Tiene el node_id y la clave pública del gateway? | Avisar antes del despliegue si falta (pantalla de enlace previo) | SW-INT-03, D28, A22 |
| Mayday activo (id), si lo hay | Opcional: confirma que el wearable sigue en mayday aunque se pierdan sus repeticiones | Sugerencia (Inf.) |

## 7. Selector, roles y gateway (D37, Anexo A.4)

| Modo | Rol Meshtastic (A.4) | Mensajes |
|---|---|---|
| Wearable | TRACKER (plan, T1.1) | Posición, latido, mayday, cancelación, inmovilidad, térmica, telemetría |
| Repetidor (infraestructura sin USB de datos) | ROUTER (REPEATER no aparece en la lista de nodos) | Telemetría, latido con modo |
| Gateway (infraestructura con USB de datos) | CLIENT por puerto serie (PV) | Confirmación de mayday (ACK); anuncio de node_id y clave pública al abrir el incidente (SW-INT-04) |

- El servidor lee el gateway por USB serie con la librería `meshtastic` de Python 2.7.11, que se publica aparte del firmware 2.7.26. La compatibilidad se comprueba en P8 (Inf.).
- El servidor debe avisar en ≤ 5 s si se pierde la conexión gateway–servidor (SIS-INT-03) y reanudar sin perder eventos ya almacenados.
- **Pendiente en H.1:** confirmar el rol del gateway y la lectura del selector con detección de USB de datos. Huecos de la ficha A.1 (WisBlock): sensor de temperatura (interno del nRF52840 o dedicado), botón, indicador (vibrador o zumbador) y selector, todos marcados PV.

## 8. Radio y regulación

- ANZ trae 1 W por defecto: hay que bajar la potencia. El RAK4631 se satura en 22 dBm aunque permite configurar hasta +30 dBm (Hernández Ortiz et al., 2026). EIRP declarado con la potencia **medida**: wearable 22 dBm + 2 dBi = 24 dBm; repetidor y gateway 22 dBm + 5,8 dBi − ~1 dB = ~26,8 dBm, **sin margen: medir** (SIS-REG-01, ficha A.1).
- Uso del canal con 20 bomberos: 6–18 % con MediumFast según los saltos (Anexo C), bajo U_canal = 25 %. T1.5 compara lo medido con la fórmula de T_mín.
- Tamaños supuestos (B2): ~50 bytes la posición, ~40 bytes el mayday (0,16 s en el aire con MediumFast) y ~20 bytes la confirmación (0,11 s).

## 9. Preguntas abiertas para el chat de firmware

En orden de prioridad. Las tres primeras bloquean P8.

1. **Número del puerto privado** (PRIVATE_APP = 256 u otro del rango privado; H.1).
2. **Formato binario de los mensajes propios**: mayday, cancelación, inmovilidad, térmica y latido. Recomendación (Inf.): un `.proto` propio con nanopb, porque Meshtastic ya lo usa y la librería de Python del servidor ya depende de `protobuf`, así que no suma dependencias. La alternativa es una estructura empaquetada little-endian con un byte de versión y uno de tipo. En ambos casos, **un campo de versión del formato**.
3. **Formato del latido** con los campos de la sección 6, incluido el indicador de "tiene la clave del gateway".
4. ¿El nodo en modo infraestructura **emite su posición GNSS** (D46)?
5. **Temperatura en la telemetría:** B2 la pone en DeviceMetrics, pero DeviceMetrics trae batería, voltaje, uso del canal, tiempo en aire y tiempo encendido, sin temperatura (Inf.; verificar en `telemetry.proto` de 2.7). ¿Va en EnvironmentMetrics, en el latido o solo en la alerta térmica?
6. **Batería con alimentación externa:** ¿2.7.26 informa `battery_level = 101` con alimentación externa (PV)? El repetidor debe informar batería y si está con alimentación externa (SIS-ENE-03).
7. **Reinicio durante un mayday:** ¿se guarda el mayday activo en flash y se retoma con el mismo id?
8. **Hora sin fix GNSS:** ¿qué hora envía el nodo si su reloj no está en hora? Propuesta: un valor que diga "sin hora" (por ejemplo, 0) en lugar de una hora falsa; el servidor siempre tiene su `ts_rx`.
9. **Fuente de aleatoriedad** del mayday_id (sección 4).
10. **Patrones de vibración o tono** distintos para "mayday enviado", "confirmación recibida" y "mayday cancelado": la propuesta está pendiente del autor (SIS-UI-03, H.1).
11. **Prueba en banco** de D28: que el mayday directo falla sin la clave del gateway y que la difusión de respaldo llega (H.1).

## 10. Qué devolver al lado del servidor

Para que la ingesta real (P8) pueda decodificar sin adivinar, este chat debería entregar:
- El número del puerto privado.
- La especificación de cada mensaje propio: el `.proto` o la tabla de bytes, con tipos, unidades, orden de bytes y versión.
- **Vectores de prueba**: un ejemplo en hexadecimal de cada mensaje con sus valores decodificados (mayday, una copia, su cancelación, latido, inmovilidad y térmica), que se convierten en pruebas automáticas del decodificador del servidor.
- Las respuestas a las preguntas 4 a 8.

En el servidor, toda la decodificación del puerto privado vive en un solo módulo marcado PROVISORIO hasta que este formato quede fijado (plan del prototipo, sección 4 del prompt).
