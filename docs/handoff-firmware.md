# Traspaso al chat de firmware: qué espera el servidor del CI de los nodos

Versión 0.4, 01-12-2026 (0.2: sugerencias aprobadas como D51 y D52, y un error de la ERS verificado en la sección 9; 0.3: D53–D55 del motor de estados del servidor, fase P2; 0.4: D60–D62 del bloque A del chat de firmware, 3 envíos con want\_ack en lugar de 5, D67 del servidor y un pendiente nuevo sobre el sensor de temperatura; 0.5: D76, el gateway debe emitir su posición GNSS; 0.6, 22-12-2026: D98–D100, D114, D122 y D123 en las secciones 1, 4, 7 y 8, fase P9d; 0.7, 26-12-2026: Formato 3 con D125 y D126, sin temperatura por radio y con el aviso de apagado térmico, secciones 4, 6 y 7). Para el chat de firmware de LoRa Beacon (T1.1, T1.6). Lo escribe el lado del servidor y la interfaz del CI (plan del prototipo, fases P0–P8) para que el firmware conozca todas las decisiones y matices que lo afectan sin leer el código.

**Jerarquía.** Manda la ERS Viva en Notion (https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407) y la base **Decisiones (Anexo F)** en el [Centro de Proyecto](https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3). Si este documento difiere de la ERS, manda la ERS; avísale al autor.
**Confianza:** Ver. verificado con fuente, Inf. inferencia, PV por verificar.

## 1. Lo esencial

1. Base: Meshtastic **2.7.26** (D21), región **ANZ**, preset **ShortSlow** fijo (D98; reemplaza a MediumFast de D19), **canal privado** con clave propia (nunca el canal por defecto), **EIRP ≤ 27 dBm** (SUBTEL). La clave del canal no va al repositorio.
2. Identidad: la **etiqueta impresa** en la carcasa es la identidad del equipo. El node_id de Meshtastic es un dato que cambia y el servidor lo guarda con historial (D27).
3. El servidor **acepta cualquier paquete del canal**, aunque venga de un node_id que no conoce, y entrega sus alertas, incluido el mayday. El CI identifica después qué equipo es (D47). Un node_id que cambia en operación no pierde datos, pero obliga al CI a identificarlo a mano: conviene que no cambie.
4. **Mayday**: mensaje directo al gateway con `want_ack` más difusión de respaldo en el canal privado (D28). Lleva un **id aleatorio de 32 bits por activación**, el mismo en todas sus copias y en su cancelación (**D50, nuevo**).
5. **Cancelación**: una nueva pulsación de T_cancel = 5 s, aceptada solo pasados T_bloqueo = 5 s desde la activación y después de soltar el botón; también vale tras el reconocimiento. Va por el mismo camino que el mayday, repite su id y lleva la última posición conocida (D31, SIS-UI-06, SW-CON-05, **D51**).
6. **El mayday activo sobrevive a un reinicio** del wearable: se retoma con el mismo id y sigue repitiéndose (**D52, nuevo**).
7. **Mensajes propios en un `.proto` propio** (nanopb), con un campo de versión del formato; hora 0 = "sin hora" (**D51, nuevo**).
8. El servidor marca **SIN REPORTE** a un wearable tras 2 × T_latido + 15 s = **135 s** sin ningún paquete (D42), y desde el primer momento si nunca envió nada (**D54, nuevo**). Cualquier paquete renueva el último contacto.
9. **Resuelto el 01-12 (bloque A):** puerto privado **300** (D60) y formato 1 de los mensajes propios en `proto/lorabeacon.proto` (D62). **Lo que aún bloquea P8:** los vectores de prueba (sección 11), T1.1 terminada y nodos reales.
10. **Temperatura interna, resuelto (D61):** viaja en el latido, en décimas de °C, cada T_latido, desde todo nodo con sensor; así llega de forma periódica, como exige D53. B2 quedó corregido (sección 9). **Pendiente nuevo:** verificar que el sensor interno del nRF52840 cumple CAP-TEMP y representa la temperatura que protege U_term (sección 10, pregunta 13).
11. Un latido con el estado local **"inmóvil"** marca la inmovilidad aunque se haya perdido el mensaje de inmovilidad (**D55**).
12. **Hora del fix (D62) y antigüedad (D67):** el servidor calcula la antigüedad de la última posición del mayday y de la cancelación como (hora de envío − hora del fix), las dos del reloj del nodo, más el tiempo desde la recepción. No le importa un desfase entre el reloj del nodo y el de la laptop, pero **las dos horas deben venir del mismo reloj**; si falta una (0), la antigüedad queda desconocida.

## 2. Decisiones que afectan al firmware

| ID | Qué fija | Qué implica para el firmware |
|---|---|---|
| D19 | MediumFast en V1, con o sin repetidores. ShortFast solo se compara en T2.1. **Reemplazada por D98: ShortSlow** | No cambiar de preset en operación |
| D21 | Meshtastic 2.7.26; se evalúa 2.8 antes de G1 | En 2.8 el número de nodo se deriva de la clave pública y cambia al actualizar (ver D27 y D47) |
| D27 | Etiqueta impresa como identidad; historial de node_id; el gateway anuncia su node_id y su clave pública al abrir el incidente | El wearable aprende el node_id y la clave del gateway de ese anuncio (SW-INT-04) |
| D28 | Mayday directo con confirmación de extremo a extremo más difusión de respaldo; al asignar se comprueba que el wearable tenga la clave del gateway (SW-INT-03) | Sin la clave pública del gateway, el mensaje directo falla: la difusión es el respaldo. Pendiente en H.1: probarlo en banco |
| D31 | Ciclo del mayday: cancelación con T_cancel tras T_bloqueo, también después del reconocimiento; el cierre lo hace la tablet con "Confirmado por" | El wearable solo cancela; no hay "cierre" desde el nodo |
| D37 | Selector de 2 posiciones: nodo (wearable) e infraestructura. En infraestructura es **gateway solo con conexión USB de datos** al servidor local y **repetidor** si no la tiene | La sola alimentación por USB (por ejemplo, en el carro) **no** debe activar el modo gateway (Inf.). El modo se informa en cada latido (SW-INT-01) |
| D46 | Posición del PM y de los repetidores: del GNSS del nodo en modo infraestructura si el firmware la emite; si no, la marca a mano el operador de RF | Para los repetidores, sigue abierta: ¿el repetidor emite su posición GNSS? |
| D76 | Cambia D46 para el PM: se marca a mano en el mapa, con la opción de tomar la posición del GNSS del gateway | **Requisito:** el nodo en modo infraestructura conectado como gateway debe entregar su posición GNSS al servidor (con su hora de fix), aunque no la difunda por radio |
| D47 (nueva) | Paquete de un node_id no registrado: se guarda, sus alertas llegan a la interfaz y el CI lo identifica | Ningún paquete se pierde por un problema de registro; ver el protocolo en `docs/protocolo-nodo-no-identificado.md` |
| D48 (nueva) | Un mayday sin incidente abierto se acepta y se gestiona igual | El wearable no necesita saber si hay un incidente abierto para enviar un mayday |
| D49 (nueva) | No se cierra un incidente con maydays sin cerrar | Solo afecta a la interfaz |
| D50 (nueva) | Id aleatorio de 32 bits por activación; el servidor aplica cuatro reglas (sección 4) | Ver la sección 4: es el cambio principal para el firmware |
| D51 (nueva) | Contrato de los mensajes propios: `.proto` propio con nanopb y un campo de versión del formato; la cancelación lleva la última posición conocida; el latido lleva el mayday activo (id) si lo hay; hora 0 = "sin hora" | El chat de firmware define el `.proto` con estos campos (secciones 3, 4, 6 y 10) |
| D52 (nueva) | El mayday activo (id, si ya fue cancelado y si ya recibió confirmación) se guarda en memoria no volátil y sobrevive a un reinicio del wearable | Al arrancar, si hay un mayday activo sin cancelar, se retoma con el mismo id: sigue repitiéndose hasta la confirmación y acepta la cancelación como siempre |
| D53 (nueva) | La alerta térmica dura mientras la última temperatura interna supere U_term y termina con una lectura posterior que no lo supere | La temperatura tiene que llegar de forma periódica, no solo con la alerta. Con la opción (c) de la sección 9 la alerta no se apagaría nunca |
| D54 (nueva) | Un wearable asignado del que nunca llegó un paquete está SIN REPORTE desde el primer momento | Conviene que el wearable envíe un latido apenas arranca, sin esperar T_latido, para que aparezca OK al enlazarlo (Inf.) |
| D55 | Un latido con el estado local "inmóvil" inicia la inmovilidad en el servidor como respaldo; un latido "en movimiento" la termina (regla E4) | El estado local del latido distingue en movimiento, quieto (aún sin cumplir T_inmóvil) e inmóvil, más "sin dato" (D62) |
| D60 (nueva) | Puerto privado 300 | Todos los mensajes propios usan el portnum 300 |
| D61 (nueva) | La temperatura interna viaja en el latido, en décimas de °C, desde todo nodo con sensor; la alerta térmica se sigue enviando al superar U_term | DeviceMetrics no lleva temperatura. Sensor: ver la pregunta 13 |
| D62 (nueva) | Formato 1 (`proto/lorabeacon.proto`): sobre con versión, hora de envío y un cuerpo; hora del fix en la última posición; número de envío en el mayday y la cancelación; latido con modo, estado local de cuatro valores, contador desde 0, clave del gateway, mayday activo solo si no está cancelado (0 = ninguno) y temperatura; inmovilidad con segundos sin movimiento y hora del último movimiento; mayday\_id nunca 0; want\_ack sin want\_response | Es el contrato con el servidor. Cambiar un campo o su significado exige subir `formato` y una decisión nueva |
| D67 (nueva, servidor) | Antigüedad de la última posición del mayday y de la cancelación por desfase medido en el reloj del nodo | La hora de envío y la del fix deben salir del mismo reloj del nodo (punto 12 de la sección 1) |

## 3. Mensajes (Anexo B2) y qué hace el servidor con cada uno

| Mensaje | Transporte | Campos mínimos | Cuándo | Qué hace el servidor |
|---|---|---|---|---|
| Posición | POSITION_APP (estándar) | lat, lon, alt, hora del fix | Al moverse más de D_mov = 12 m, respetando T_mín ≈ 23 s (ShortSlow, provisorio; D122); quieto, cada T_reposo = 300 s (SIS-UBI-01) | Guarda lat/lon (WGS-84); la interfaz muestra UTM. Renueva el último contacto. La antigüedad de la posición se muestra aparte del estado |
| Telemetría | **Retirada por radio (D99, D123).** La batería va en el latido; el gateway entrega sus métricas locales por USB | Gateway por USB: batería, uso del canal, tiempo en aire | El servidor lee el gateway cada 15 s; `T_tel` ya no existe | Batería bajo B_baja = 20 % → "batería baja" (SIS-CON-07). `channel_utilization` y `air_util_tx` se comparan con U_canal = 25 % (SIS-RAD-03). Ver las preguntas 5 y 6 de la sección 9 |
| Latido | Puerto privado 300 (D60) | modo (según el rol, D123), estado local, contador, clave del gateway, mayday activo (D51) y batería (`bat_pct`, 101 = externa); formato 3 (D62, D99, D125: sin temperatura) | Cada T_latido = 60 s; el gateway solo al arrancar (su anuncio, D123) | Renueva el último contacto; muestra el modo del nodo (SIS-CON-08); el estado local termina o inicia la inmovilidad (E4, D55) |
| Mayday | Puerto privado 300; directo al gateway con want_ack (sin want_response) + difusión de respaldo (D28, D62) | **mayday_id (uint32 aleatorio, nunca 0, D50)**, hora de envío, última posición conocida con la hora de su fix, número de envío (D62) | Al activar con T_mayday = 2 s sostenidos. Meshtastic hace 3 envíos (el original y 2 reintentos; Ver. en la 2.7.26, NUM\_RELIABLE\_RETX = 3) y luego el firmware repite cada T_latido hasta la confirmación | Alarma prioritaria con nombre, cuadrilla y última posición en < 10 s de extremo a extremo (SIS-CON-02). Reglas de D50 |
| Confirmación de mayday | Mensaje `Confirmacion` en el puerto 300, del servidor al wearable por el gateway (D99, D111) | `mayday_id` | Cada vez que llega una copia de un mayday abierto; con el gateway caído queda en cola | El firmware avisa al bombero por vibración o tono (SW-CON-02) |
| Cancelación de mayday | Puerto privado 300, mismo camino que el mayday (D28) | **mayday_id de la activación que cancela**, hora de envío, **última posición conocida con la hora de su fix (D51, D62)**, número de envío | Al aceptar la pulsación de T_cancel (SIS-UI-06) | "Cancelado por bombero", visible hasta que el CI lo cierra (SIS-CON-10, D31) |
| Inmovilidad | Puerto privado 300 | segundos sin movimiento y hora del último movimiento (D62) | Al cumplirse T_inmóvil = 150 s sin movimiento (acelerómetro, SW-CON-01) | Estado "inmóvil" (SIS-CON-03) |
| Apagado térmico | Puerto privado 300, difusión con want_ack | Sin campos (D125) | En el escalón 2 de la protección térmica local (D118), justo antes de apagarse; nunca con un mayday activo | "Equipo apagado por calor — controlar por radio", aviso y no mayday, hasta el próximo paquete del nodo (D126) |

**De cada paquete, el servidor guarda** (SIS-DAT-03, tabla `evento`): node_id de origen (`from`), hora de recepción local del servidor (`ts_rx`), hora de envío que informe el nodo (`ts_tx`), RSSI y SNR de la recepción en el gateway, y saltos = `hop_start − hop_limit`. `hop_start`, `hop_limit`, `rx_rssi`, `rx_snr` y `rx_time` están en `MeshPacket` (Ver. en los protobuf de la librería de Python 2.7.11; confírmalo para el firmware 2.7.26). Para medir H1 y la latencia del mayday, **cada mensaje propio lleva la hora de envío** (UTC, segundos o mejor), con 0 si el nodo no tiene una hora válida (D51).

**Prioridad del estado que se muestra** (D43, D126): mayday > cancelado por bombero > inmóvil > apagado térmico > sin reporte > batería baja > OK.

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

**Aprobado por el autor el 01-12** (antes eran sugerencias):
- **La cancelación lleva la última posición conocida** (D51). Si el mayday nunca llegó (regla 4), es la única posición que verá el CI.
- **El mayday activo sobrevive a un reinicio** (D52). Se guardan en memoria no volátil el id, si ya fue cancelado y si ya llegó la confirmación. Al arrancar, un mayday activo sin cancelar se retoma con el mismo id: sigue repitiéndose hasta la confirmación y acepta la cancelación con las mismas reglas de T_bloqueo y T_cancel. Si ya había sido cancelado pero la cancelación no se confirmó, se sigue repitiendo la cancelación. Sin esto, un reinicio en mitad de un mayday dejaría de repetirlo sin que el bombero lo sepa. Por resolver en este chat: dónde se guarda (flash interna del nRF52840 o el sistema de archivos que usa Meshtastic) y el desgaste por escrituras, que son pocas (una por activación y una por cancelación). Inf.

## 5. Identidad, node_id y nodos no identificados (D27, D47)

- El servidor busca el equipo por el node_id de cada paquete. Si el node_id no está registrado, guarda el paquete igual y el CI lo identifica como un equipo registrado cuyo node_id cambió o como uno nuevo. Las causas probables y el procedimiento están en `docs/protocolo-nodo-no-identificado.md`.
- Lo que el firmware puede hacer para que esto pase poco:
  - Mantener el node_id estable en operación. En 2.7 depende del hardware (Inf.); en 2.8 se deriva de la clave pública (D21).
  - Reproducir la configuración de cada nodo desde un archivo versionado (SIS-MNT-02), con la etiqueta impresa asociada a su node_id, para dar de alta los equipos en el servidor antes de salir.
  - Si se actualiza el firmware, anotar el node_id nuevo de cada etiqueta antes de volver a operar.

## 6. Latido: para qué usa el servidor cada campo

El formato quedó fijado el 01-12 en `proto/lorabeacon.proto` (D62). El simulador del servidor ya entrega estos campos con los valores y las unidades del formato 1; el decodificador de bytes llega en P8 con los vectores de prueba. Uso de cada campo:

| Campo | Para qué | Requisito |
|---|---|---|
| Modo informado: wearable, repetidor o gateway | Mostrar el modo de cada nodo; el modo de infraestructura se deduce de la conexión USB de datos (D37) | SIS-CON-08, SW-INT-01 |
| Estado local: en movimiento, quieto o inmóvil | Terminar la inmovilidad (E4: un latido "en movimiento" o una posición a más de D_mov) e iniciarla como respaldo si el latido dice "inmóvil" y se perdió el aviso (D55) | SIS-CON-03, E4, D55 |
| Contador | Detectar latidos perdidos, medir la entrega y detectar reinicios del wearable (`contador` cae respecto al último recibido) | SIS-DAT-03, H1 |
| ¿Tiene el node_id y la clave pública del gateway? | Avisar antes del despliegue si falta (pantalla de enlace previo) | SW-INT-03, D28, A22 |
| Mayday activo (id), solo mientras no esté cancelado; 0 = ninguno | Confirma que el wearable sigue en mayday aunque se pierdan sus repeticiones. Para el servidor es una copia más (regla 2 de D50): si el mayday nunca llegó, el latido lo crea | D51, D62 |
| `numero_servicio` (`uint32` campo 7, opcional; `0` = sin asignar) | Identificación automática del voluntario contra el padrón offline del CBP en el PM. Dato **volátil** (RAM): se limpia al apagar el wearable. `0` nunca sobreescribe una caracterización manual previa del PM; si `contador` cae (reinicio) y llega `0`, el PM sugiere al CI restaurar el voluntario previo | Rediseño CBP 04-12 |

**Flujo futuro previsto para caracterización automática desde carro (OBAC):**
- Una app en la **tablet del OBAC** (en ruta al incidente) empareja por **BLE** con el nodo OBAC y envía las asignaciones `(etiqueta/node_id → numero_servicio)` por difusión LoRa en el canal privado.
- Cada wearable destinatario almacena su `numero_servicio` en memoria volátil (se borra al apagar) y comienza a incluirlo en el campo `numero_servicio` de cada `Latido`.
- Mientras este flujo no esté implementado en firmware, los wearables simplemente omiten el campo (`0`) y el servidor sigue funcionando con caracterización manual en PM o nodos anónimos.

## 7. Selector, roles y gateway (D37, Anexo A.4)

| Modo | Rol Meshtastic (A.4) | Mensajes |
|---|---|---|
| Wearable | CLIENT\_MUTE (D100: no retransmite) | Posición, latido con batería, mayday, cancelación, inmovilidad, apagado térmico |
| Repetidor (infraestructura sin USB de datos) | ROUTER (REPEATER no aparece en la lista de nodos) | Latido marcado como infraestructura, con su batería (D123) |
| Gateway (infraestructura con USB de datos) | CLIENT por puerto serie (PV) | Sin latido por radio (D123): estado por USB. Baja la `Confirmacion` del mayday (D99); anuncio de node_id y clave pública al abrir el incidente (SW-INT-04) |

- El servidor lee el gateway por USB serie con la librería `meshtastic` de Python 2.7.11, que se publica aparte del firmware 2.7.26. La compatibilidad se comprueba en P8 (Inf.).
- El servidor debe avisar en ≤ 5 s si se pierde la conexión gateway–servidor (SIS-INT-03) y reanudar sin perder eventos ya almacenados.
- **Pendiente en H.1:** confirmar el rol del gateway y la lectura del selector con detección de USB de datos. Huecos de la ficha A.1 (WisBlock): botón, indicador (vibrador o zumbador) y selector, marcados PV. El sensor de temperatura será el interno del nRF52840 (D61), por verificar contra CAP-TEMP (pregunta 13).
- **Pendiente en H.1:** el repetidor con rol ROUTER queda en `rebroadcast_mode` CORE\_PORTNUMS\_ONLY en la 2.7.26 y no retransmite el puerto 300: fijar ALL en un segundo paso y probarlo en banco.

## 8. Radio y regulación

- **D114:** en terreno ningún nodo supera EIRP 27 dBm; repetidor y gateway van siempre en modo normativo y el permisivo es solo de banco, con aviso de `configurar_nodo.py`.
- ANZ trae 1 W por defecto: hay que bajar la potencia. El RAK4631 se satura en 22 dBm aunque permite configurar hasta +30 dBm (Hernández Ortiz et al., 2026). EIRP declarado con la potencia **medida**: wearable 22 dBm + 2 dBi = 24 dBm; repetidor y gateway 22 dBm + 5,8 dBi − ~1 dB = ~26,8 dBm, **sin margen: medir** (SIS-REG-01, ficha A.1).
- Uso del canal con 20 bomberos: 3,2–9,5 % con ShortSlow según los saltos (Anexo C, recalculado el 22-12, D122; con MediumFast era 6–18 %), bajo U_canal = 25 %. T_mín = 20 × 3 saltos × 0,095 s / 25 % ≈ 23 s, provisorio. T1.5 compara lo medido con la fórmula.
- Tamaños (B2, recalculados el 22-12 para ShortSlow con la fórmula de Semtech): mayday de 57 bytes en la difusión (0,11 s) y de 69 bytes en el mensaje directo (0,12 s); confirmación de ~27 bytes (0,07 s); latido de 40–54 bytes (0,09–0,10 s). Ida y vuelta del mayday directo: 0,19 s con 1 salto y 0,57 s con 3. Con MediumFast (01-12) eran 0,19 / 0,22 / 0,13 / 0,16–0,18 s. Antes: ~40 bytes el mayday (0,16 s) y ~20 bytes la confirmación (0,11 s).

## 9. Error detectado en la ERS: la temperatura no está en DeviceMetrics (resuelto con D61)

**Resuelto el 01-12:** la temperatura interna viaja en el latido (opción b), verificado también en el `telemetry.proto` de la 2.7.26. B2 y SW-ENE-01 quedaron corregidos. Se conserva el análisis como antecedente.

**Qué dice la ERS.** En B2, la fila "Telemetría" dice "TELEMETRY_APP, DeviceMetrics (estándar): batería, voltaje, uso del canal, tiempo en aire, temperatura". SW-ENE-01 pide enviar la temperatura interna cada T_tel, y SIS-CON-06, CAP-TEMP y HW-SEG-01 dependen de ella.

**Qué dice Meshtastic.** Revisado en los protobuf de la librería de Python `meshtastic` 2.7.11, la que usa el servidor:
- `DeviceMetrics` tiene solo `battery_level`, `voltage`, `channel_utilization`, `air_util_tx` y `uptime_seconds`. **No tiene temperatura.**
- La temperatura está en `EnvironmentMetrics.temperature`, que se envía como otra variante del mismo mensaje `Telemetry`, con su propio intervalo y su configuración del módulo de telemetría de ambiente.

Conf.: Ver. para la librería de Python 2.7.11. Falta confirmarlo en el `telemetry.proto` del firmware 2.7.26, aunque lo esperable es que coincidan.

**Qué hay que decidir en este chat**, con una recomendación para que el autor corrija B2:
- (a) **`EnvironmentMetrics.temperature`** con la temperatura interna del nRF52840 o de un sensor dedicado. Es un mensaje estándar y el servidor ya lo decodifica, pero puede requerir declarar un sensor o un módulo de ambiente en el firmware, y suma un paquete por intervalo.
- (b) **Un campo de temperatura en el latido propio** (D51). No suma paquetes, porque va cada T_latido y a mayor resolución temporal, pero no es estándar.
- (c) **Solo la alerta térmica** al superar U_term. No cumple SW-ENE-01, que pide la temperatura cada T_tel.

Inf.: (b) parece la más barata en canal. La decisión queda en este chat y la corrección de B2, en manos del autor.

**Desde D53 (01-12)** la alerta térmica termina con una lectura posterior que no supera U_term. La opción (c) deja la alerta encendida para siempre, así que no sirve; (a) y (b) sí.

## 10. Preguntas abiertas para el chat de firmware

Resueltas el 01-12 en el bloque A: 1 (puerto 300, D60), 2 y 3 (formato 1, D62), 5 (temperatura en el latido, D61) y 10 (hora del fix, D62). Siguen abiertas, en orden de prioridad:

1. ~~Número del puerto privado~~: 300 (D60).
2. ~~Contenido del `.proto`~~: formato 1 (D62).
3. ~~Campos del latido~~: formato 1 (D62).
4. **Posición GNSS en modo infraestructura.** El gateway **debe** entregarla al servidor (D76): ¿por qué vía (la posición propia de Meshtastic por el USB o un mensaje propio) y con qué frecuencia? Para el repetidor, ¿la emite (D46)?
5. ~~Transporte de la temperatura interna~~: en el latido (D61).
6. **Batería con alimentación externa:** ¿2.7.26 informa `battery_level = 101` con alimentación externa (PV)? El repetidor debe informar batería y si está con alimentación externa (SIS-ENE-03).
7. **Dónde se guarda el mayday activo** (D52) y cómo se evita el desgaste de la flash.
8. **Hora sin fix GNSS:** confirmar que el nodo envía 0 cuando su reloj no tiene una hora válida (D51), y cómo sabe que no la tiene.
9. **Fuente de aleatoriedad** del mayday_id (sección 4).
10. ~~Hora del fix de la "última posición conocida"~~: campo `ts_fix` (D62); el servidor la usa con D67.
11. **Patrones de vibración o tono** distintos para "mayday enviado", "confirmación recibida" y "mayday cancelado": la propuesta está pendiente del autor (SIS-UI-03, H.1).
12. **Prueba en banco** de D28: que el mayday directo falla sin la clave del gateway y que la difusión de respaldo llega (H.1).
13. **Sensor de temperatura (nuevo, H.1):** el sensor interno del nRF52840 mide la temperatura del chip, no la del aire dentro de la carcasa. ¿Cumple CAP-TEMP (resolución ≤ 1 °C hasta al menos 80 °C) y representa la temperatura que protege U_term = 60 °C? Rango, resolución, precisión y desfase chip–carcasa, a medir en T5.3. PV.
14. **Latido al arrancar** (sugerencia del servidor por D54): enviar el primer latido sin esperar T_latido, para que el equipo aparezca OK al enlazarlo.
15. **Detalle de D52 (H.1):** si el wearable se reinicia con una cancelación aún sin confirmar, ¿sigue repitiendo la cancelación? (propuesta: sí).

## 11. Qué devolver al lado del servidor

Ya entregado el 01-12: el puerto (D60), el `.proto` (D62) y la decisión sobre la temperatura (D61). Falta, para que la ingesta real (P8) pueda decodificar sin adivinar:
- **Vectores de prueba**: un ejemplo en hexadecimal de cada mensaje con sus valores decodificados (mayday, una copia, su cancelación, latido, inmovilidad y térmica), que se convierten en pruebas automáticas del decodificador del servidor.
- Las respuestas a las preguntas 4, 6 a 9 y 13 a 15.

En el servidor, toda la decodificación del puerto privado vive en un solo módulo (`server/lora_beacon/ingest/puerto_privado.py`), que ya conoce el puerto 300 y el formato 1. El decodificador de bytes se escribe en P8 contra los vectores de prueba.
