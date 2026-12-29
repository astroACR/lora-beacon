# Plan de implementación del firmware de los nodos (V1 forestal)

Versión 0.2, 01-12-2026. Estado: **aprobado por el autor el 01-12-2026** (P-F1 a P-F5 = D69–D73 de la ERS).
Manda la **ERS Viva** en Notion (https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407; decisiones en **Decisiones (Anexo F)**). Lo que el servidor espera del firmware está en `docs/handoff-firmware.md`; el contrato de los mensajes propios, en `proto/`.
Confianza: **Ver.** verificado con fuente (firmware en la etiqueta `v2.7.26.54e0d8d`, salvo que se diga otra cosa), **Inf.** inferencia, **PV** por verificar.

## 1. Objetivo y alcance

Llevar el firmware de los nodos de V1 de "Meshtastic 2.7.26 sin cambios" a un firmware que cumpla los requisitos de firmware de la ERS (capítulo 7.1) en el kit WisBlock (ficha A.1).

Cubre **T1.1** (configurar nodos) y **T1.6** (interfaz física del wearable), y la parte de firmware de **T1.5** (banco de capacidad), **T5.4** (autonomía) y **G1** (50 maydays en menos de 10 s, autonomía ≥ 12 h). Entrega a **P8** del plan del prototipo del CI los vectores de prueba (ya en `proto/vectores/`) y los primeros paquetes reales del puerto 300.

**Fuera de este plan:** V2 (barómetro, sellado, corte de carga), V3 (UWB), la Rev B y el seguimiento por cuadrilla en incidentes masivos (H.1).

## 2. Dónde vive el código

**P-F1 (D69):** un **fork propio de `meshtastic/firmware`**, incluido en este repositorio como **submódulo `firmware/`** y fijado a un commit.

| Opción | A favor | En contra |
|---|---|---|
| **Fork + submódulo `firmware/`** (elegida) | Cada commit de `lora-beacon` fija la versión exacta del firmware. La licencia GPL-3.0 del firmware queda en su propio repositorio. Pasar a la 2.8 (D21) es un rebase de una rama corta | Dos repositorios; hay que actualizar el puntero del submódulo |
| Copiar el árbol del firmware en este repositorio | Un solo repositorio | Mezcla código GPL-3.0 con la tesis, que no declara licencia. El repositorio crece mucho y el rebase a la 2.8 se vuelve un merge manual |
| Archivos `.patch` aplicados sobre la etiqueta al compilar | Repositorio liviano | Frágil: cualquier cambio de contexto rompe el parche. Difícil de depurar |

Reglas del fork:
- Rama `lb/2.7.26`, creada desde la etiqueta `v2.7.26.54e0d8d`. Ver.: esa etiqueta existe y apunta al commit `54e0d8d`.
- Todo el código propio va en `src/modules/lorabeacon/`. Los archivos de Meshtastic que se tocan se anotan en la tabla de la sección 11, para que el rebase sea predecible. Se espera tocar `src/modules/Modules.cpp` (registro del módulo, como los demás módulos ahí; Ver.), el `platformio.ini` de un entorno nuevo y, con C1, la variante.
- Licencia: el firmware es GPL-3.0 (Ver., `LICENSE`). Prestar equipos a bomberos o a la comandancia es distribuir: hay que poder entregar el código fuente del fork a quien reciba un equipo. El fork puede ser privado mientras nadie más reciba equipos (Inf.; no es asesoría legal).

## 3. Cómo se compila y se carga

**P-F2 (D70):** PlatformIO, el mismo sistema que usa Meshtastic, con integración continua en el fork.

| Pieza | Elección | Conf. |
|---|---|---|
| Compilador | PlatformIO Core (CLI), o la extensión de VS Code. Entorno nuevo `rak4631_lorabeacon`, que extiende `env:rak4631` (`variants/nrf52840/rak4631/platformio.ini`) y agrega `-D LORABEACON=1` y `src/modules/lorabeacon/` | Ver. el entorno base; Inf. compilar en Windows (el equipo no tiene PlatformIO instalado hoy) |
| Dependencias | Las fija Meshtastic en sus `.ini`; nanopb 0.4.9.1 (`platformio.ini:80-81`) | Ver. |
| Binario | `.pio/build/rak4631_lorabeacon/firmware.uf2`. El script `extra_scripts/nrf52_extra.py` convierte el `.hex` a `.uf2` | Ver. |
| Carga | Doble toque en reset del RAK4631 → aparece una unidad USB → se copia el `.uf2`. Alternativa: `pio run -t upload` por el puerto serie | Inf. (cargador UF2 de Adafruit del RAK4631); PV en el primer equipo |
| Versión | `2.7.26-lb.N`, visible con `meshtastic --info`; `N` sube con cada binario que se carga a un equipo | PV el mecanismo |
| Pruebas nativas | `pio test -e native` con Unity (`test/README.md`). En Windows corren en Docker: `bin/test-native-docker.sh` (Docker Desktop está instalado, pero hoy detenido, y no hay una distribución de WSL con compilador) | Ver. la guía; PV en esta máquina |
| Integración continua | GitHub Actions en el fork: compilar `rak4631_lorabeacon` y correr las pruebas nativas en cada push. Si el fork es privado, consume minutos de la cuota | Inf. |

## 4. Arquitectura del firmware

Un módulo de Meshtastic más lógica pura, separada del hardware para poder probarla sin equipos.

| Pieza | Qué hace | Se prueba en |
|---|---|---|
| `LoraBeaconModule` (`SinglePortModule` en el puerto 300 + hilo propio) | Envía el latido cada T\_latido y uno al arrancar (B4). Envía mayday, cancelación, inmovilidad y térmica. Recibe los latidos de los otros nodos (para saber cuál es el gateway) | Banco |
| Codec (nanopb, generado desde `proto/lorabeacon.proto`) | Codifica y decodifica el formato 1 | Nativa: byte a byte contra `proto/vectores/formato1.json` |
| Máquina del botón | T\_mayday, T\_bloqueo, T\_cancel y "después de soltar" (SIS-UI-04 y 06) | Nativa, con tiempos simulados |
| Máquina del mayday | Estados inactivo, activo, confirmado y cancelando; mayday\_id, n\_envio, repetición cada T\_latido, estado guardado (D52) | Nativa + banco |
| Detector de inmovilidad | Estado local de tres valores (D55) desde el acelerómetro | Nativa con trazas grabadas + banco |
| Adaptadores | Botón, indicador, temperatura (`sd_temp_get`), acelerómetro, memoria no volátil, selector y USB | Banco |

Detalles ya verificados en el código de la 2.7.26:
- **El ACK se detecta como lo hace `CannedMessageModule`:** paquete `ROUTING_APP` dirigido a uno, con `request_id` igual al id del paquete enviado (`CannedMessageModule.cpp:2155-2158`). Si se agotan los 3 envíos llega un NAK `MAX_RETRANSMIT` (`NextHopRouter.cpp:280-285`); con eso el firmware sabe que debe seguir repitiendo cada T\_latido. Ver.
- **El mayday sale con `want_ack` y sin `want_response`** (D62; `MeshModule.cpp:186-196`). Ver.
- **Sin la clave del gateway, el mensaje directo se rechaza** con `PKI_SEND_FAIL_PUBLIC_KEY` (`Router.cpp:661-664`), y la difusión de respaldo sale igual (D28). Ver. en el código; se prueba en B-03.
- **La hora:** `getValidTime(calidad mínima)` devuelve 0 si la calidad del reloj no alcanza (`RTC.cpp:455-458`; calidades en `RTC.h:11-27`). Que el umbral sea GPS o "desde la red" lo decide B3. Ver.
- **La aleatoriedad:** `HardwareRNG::fill` usa el RNG del nRF52840 (`HardwareRNG.cpp:104-108`). B2 lo decide. Ver.
- **El acelerómetro:** Meshtastic ya maneja el LIS3DH del RAK1904 en `AccelerometerThread` (`src/motion/AccelerometerThread.h:101-102`). Hay que ver si se reutiliza o se comparte el sensor sin choques (B5). PV.
- **El repetidor:** al pasar al rol ROUTER, el firmware debe volver a poner `rebroadcast_mode = ALL`, porque el cambio de rol lo deja en `CORE_PORTNUMS_ONLY` (A.4; `NodeDB.cpp:949-955`). Con el selector (C1), ese cambio lo hace el propio firmware al arrancar. Ver.

## 5. Contrato con el servidor

**P-F3 (D71):** la fuente única del `.proto` y de los vectores es `proto/` de este repositorio. El fork guarda una copia de `lorabeacon.proto` y `formato1.json` en `src/modules/lorabeacon/proto/`, junto con el código nanopb generado. Su prueba nativa exige que cada vector salga con los mismos bytes. En este repositorio, cuando el submódulo `firmware/` está presente, una verificación compara las copias del fork con `proto/` y falla si difieren. Así el CI del fork no depende de este repositorio y una copia desactualizada no pasa sin que se note. Inf.

El formato 1 no usa `string` ni `repeated`, así que nanopb no necesita un archivo `.options`. Usa `optional` de proto3 (`temp_dc`), que Meshtastic ya emplea en `telemetry.proto` con la misma versión de nanopb. Inf.; se confirma al generar.

## 6. Configuración versionada (T1.1, SIS-MNT-02)

**P-F4 (D72):**
- **`config/nodos/`** (lo anuncia `config/README.md`): un archivo por modo (wearable, repetidor, gateway) con región ANZ, preset ShortSlow (D98), rol (CLIENT\_MUTE, ROUTER, CLIENT; D100), intervalos y potencia (límite EIRP único en `parametros.toml`, D114). **Sin la clave**, que va en `config/canal.local.toml` (ignorado por `*.local.*`) o en la variable `LORA_BEACON_PSK`.
- **`scripts/configurar_nodo.py`**: aplica la configuración por USB con la librería `meshtastic`, que el servidor ya usa (se corre con `uv run --project server`). Lo hace en dos pasos: primero el rol y después `rebroadcast_mode`. Luego relee la configuración y falla si algo no calza: el canal por defecto, una potencia sobre la permitida o un `rebroadcast_mode` distinto de `ALL` en el repetidor. Anota la etiqueta impresa y el node\_id en `config/nodos/inventario.csv`, que no tiene datos personales (handoff, sección 5).
- **Valores fijados al compilar:** `userPrefs.jsonc` acepta región, preset, número de canal, rol y nombre y clave del canal (`USERPREFS_CONFIG_LORA_REGION`, `USERPREFS_LORACONFIG_MODEM_PRESET`, `USERPREFS_CHANNEL_0_*`; Ver.). Propuesta: fijar región, preset y nombre del canal, para que un equipo recién cargado no transmita en el canal por defecto ni fuera de ANZ. **No fijar la clave**, que quedaría dentro del binario y en un archivo versionado del fork.
- **Potencia:** `userPrefs` no tiene una clave para la potencia (Ver.). El módulo propio limita `lora.tx_power` a 22 dBm al arrancar. **Corrección del 01-12:** en el RAK4631 el driver ya limita el SX1262 a 22 dBm (`SX126xInterface.cpp:21-22, 248-249`; Ver.), así que el 1 W de ANZ no sale al aire, y el límite propio solo deja el tope explícito si cambia la plataforma. El riesgo real es la antena: con 22 dBm, una antena de más de 5 dBi (menos la pérdida del cable) supera 27 dBm EIRP. Por eso la potencia de cada modo en `config/nodos/` sale de la ganancia de su antena, y `configurar_nodo.py` rechaza una combinación que pase de 27 dBm (H.1). El EIRP se declara con la potencia medida (SIS-REG-01, B-11).

## 7. Cómo se prueba

| Nivel | Dónde | Qué cubre |
|---|---|---|
| N1 Nativa | PC (Docker o CI), sin hardware | Codec contra vectores, máquinas del botón y del mayday, detector de inmovilidad, límite de potencia |
| N2 Escritorio | 1 nodo por USB | Arranque, versión, configuración, lectura de temperatura, registros por el serie |
| N3 Banco de radio | 2 a 6 nodos y la laptop | Pruebas B-01 a B-11 |
| N4 Personas | Bomberos con guantes | T1.6. **Requiere la autorización de G0** (ética y comandancia), porque participan personas |

**Montaje del banco.** Todos los nodos están en la misma mesa y se oyen directo. Para forzar saltos (A → repetidor → gateway) hay que atenuar físicamente: cable con atenuadores (como en Hernández Ortiz et al., 2026), cajas blindadas o salas separadas con la potencia mínima. **La lista de ignorados de Meshtastic no sirve:** filtra por el remitente original (`p->from`), así que también descarta lo que el repetidor retransmite (`Router.cpp:849-850`). Ver.

**Latencia sin sincronizar relojes.** El wearable y el gateway van conectados a la misma laptop. Una compilación de pruebas (`-D LB_PRUEBAS`, nunca en la de operación) dispara el mayday por el serie, y la laptop mide desde el disparo hasta que el gateway lo entrega, con un solo reloj. Para incluir el botón, un relé o un optoacoplador lo presiona. El mecanismo exacto del disparo es PV.

| Prueba | Qué comprueba | Criterio | Fase | Traza |
|---|---|---|---|---|
| B-01 | 6 nodos con la configuración versionada se ven; un 7.º nodo con el canal por defecto no ve nada | 6/6 en la lista de nodos; 0 paquetes en el 7.º | FW1 | T1.1, SIS-RAD-01 |
| B-02 | El repetidor retransmite el puerto 300: primero con el firmware sin cambios y `sendData(portNum=300)` desde la laptop, en `CORE_PORTNUMS_ONLY` y luego en `ALL` | Con `ALL` llega, con `CORE_PORTNUMS_ONLY` no | FW1 | A.4, H.1 |
| B-03 | D28: sin la clave del gateway, el mensaje directo falla y la difusión de respaldo llega | El registro muestra `PKI_SEND_FAIL_PUBLIC_KEY`; el servidor recibe la difusión | FW3 | D28, H.1 |
| B-04 | ACK y repetición: con el gateway prendido, vibra al confirmar; con el gateway apagado, 3 envíos y luego uno cada T\_latido con `n_envio` creciente | Según el criterio | FW3 | SW-CON-02 |
| B-05 | Reinicio en mitad del mayday y de una cancelación | Retoma con el mismo id (D52) | FW3 | D52 |
| B-06 | Latencia de 50 maydays por radio (1 y 3 saltos) | Percentil 100 informado; meta de G1 < 10 s de extremo a extremo | FW3, FW7 | SIS-CON-02, G1 |
| B-07 | Uso del canal: `channel_utilization` y `air_util_tx` medidos frente a la fórmula | Informe de error predicho frente a medido | FW7 | T1.5, SIS-RAD-03 |
| B-08 | Hora: `ts_tx = 0` hasta tener una hora válida, y la hora correcta después | Según la regla de B3 | FW2 | D51 |
| B-09 | Selector y USB: solo alimentado por USB → repetidor; con USB de datos → gateway | Modo correcto en el latido | FW5 | D37, SW-INT-01 |
| B-10 | Autonomía con el perfil real | ≥ 12 h (con PPK2, o descargando la batería mientras se registra la telemetría) | FW7 | T5.4, SIS-ENE-01 |
| B-11 | Potencia medida y EIRP | ≤ 27 dBm EIRP declarado con el valor medido | FW1 | SIS-REG-01 |

Los registros de las pruebas sin personas se guardan en `data/banco/` (ignorada por git) y su resumen en la sección 11. Los de N4 nunca salen de `data/` (datos personales).

## 8. Fases

Una fase por sesión, en orden. Al cerrar una fase se marca su casilla y se anotan las desviaciones en la sección 11. Cada fase indica qué decisiones pendientes del chat de firmware (bloques B a E, sección 12) la bloquean.

- [ ] **FW0. Entorno y fork (diciembre).** Fork público `astroACR/lb-firmware` (GPL-3.0), rama `lb/2.7.26` (`73657a9af`) desde `v2.7.26.54e0d8d`, submódulo `firmware/`, variante derivada `rak4631_lorabeacon` (`BUTTON_PIN = 31` / `P0.31`, región `ANZ`, preset `MediumFast`, canal `"cbpmesh"` sin PSK, versión `2.7.26-lb.0`), módulo esqueleto puerto `300`, prueba nativa `test_lorabeacon` y CI (`lorabeacon-ci.yml`). **Avance verificado (11-12-2026):** binario `.uf2` compilado localmente en laptop (`PlatformIO 6.2.0`, 1.519.104 B) y en GitHub Actions Ubuntu (`run 48709811692`); `pio test -e coverage -f test_lorabeacon` en verde en CI Ubuntu (Docker Desktop local quedó detenido; requiere inicio manual en Windows). **Pendiente para marcar `[x]`:** carga física en el primer `RAK4631` (llegada estimada próxima semana) para confirmar `2.7.26-lb.0` vía `meshtastic --info`.
- [ ] **FW1. Configuración versionada y T1.1 (diciembre).** `config/nodos/{wearable,repetidor,gateway}.toml`, `config/nodos/canal.ejemplo.toml`, `scripts/configurar_nodo.py` (reglas `EIRP <= 27 dBm`, rechazo `AQ==`, doble paso `rebroadcast_mode = ALL`, actualización de `config/nodos/inventario.csv`) y pruebas unitarias `server/tests/test_fw1_configurar_nodo.py`. **Avance verificado (11-12-2026):** perfiles, script CLI (`--dry-run` en 3 modos) y `test_fw1_configurar_nodo.py` (`9 passed`; suite completa `server/` `384 passed, 4 failed` preexistentes en `test_redisenio_cbp.py`); hardware físico `RAK4631` aún pendiente de recepción (próxima semana). **Pendiente para marcar `[x]`:** pruebas físicas `B-01`, `B-02` y `B-11` en banco con nodos reales y cerrar `T1.1` / destrabar `P8b`.
- [ ] **FW2. Codec y latido (diciembre–enero).** nanopb desde `proto/`, prueba nativa contra los vectores y latido cada T\_latido y al arrancar, con temperatura, contador y clave del gateway. El modo queda fijo en wearable hasta FW5 y el estado en "sin dato" hasta FW4. Prueba B-08. **Acepta:** los vectores del latido salen con los mismos bytes; el servidor (P8) decodifica latidos de equipos reales. Bloquea: B3 y B4; D1 (sensor de temperatura: el interno del nRF52840 sirve de forma provisoria). **Avance verificado (13-12-2026, `lb/2.7.26` @ `335f56491`):** contrato `proto/` copiado y generado con `nanopb-0.4.9.1` (`src/modules/lorabeacon/proto/lorabeacon.pb.{h,cpp}` + `lb_codec.{h,cpp}`), verificación cruzada agregada en `proto/vectores/generar.py --verificar` y `server/tests/test_p8a_puerto_privado.py` (`44 passed`), `LoraBeaconModule` emite `Latido` a 5 s del arranque y cada 60 s con temperatura (`SHTC3` con fallback `sd_temp_get`), contador creciente, detección de clave de gateway desde latidos `GATEWAY`, tope `22 dBm` y `ts_tx = getValidTime(RTCQualityFromNet)` (`0` sin hora válida), versión `2.7.26-lb.1` (`.uf2` 1.522.688 B) y pruebas nativas Unity (`test_lorabeacon`: 21/21 vectores de `formato1.json`, conversiones térmicas, tracker de gateway y regla RTC `B-08`) en verde en CI (`run 49184338275`). **Pendiente para marcar `[x]`:** prueba física `B-08` e ingesta real desde nodos en `P8b`.
- [ ] **FW3. Mayday y cancelación (enero).** Botón, máquina del mayday, mensaje directo + difusión, ACK, repetición, `n_envio`, estado guardado e id aleatorio. Pruebas B-03 a B-06. **Acepta:** D28 probado; 50 maydays con su latencia medida; un reinicio retoma el mayday. Bloquea: B1, B2, B6, B7 (indicadores mínimos) y D1 (botón).
- [ ] **FW4. Inmovilidad y térmica (enero–febrero).** Detector con el RAK1904, estado local en el latido y mensaje de inmovilidad. La alerta térmica por U\_term se retiró (`D125`): queda la protección térmica local de `D118`, ya escrita (ver nota del 26-12). **Acepta:** la inmovilidad se dispara a T\_inmóvil ± 5 s en banco; los vectores de inmovilidad salen con los mismos bytes. Bloquea: B5 y D1.
- [ ] **FW5. Infraestructura (febrero).** Selector, detección de USB de datos, cambio de rol con `rebroadcast_mode = ALL`, latido con el modo, posición GNSS en infraestructura y batería con alimentación externa. Prueba B-09. **Acepta:** SW-INT-01 en banco. Bloquea: C1, C2, C3 y D1 (selector).
  - **Avance sin nodos (26-12-2026, `lb/2.7.26` @ `17b10d362`, versión `2.7.26-lb.2`, B-0009):** Formato 3 (`D125`): el latido sale sin temperatura y con el modo según el rol de Meshtastic (`CLIENT_MUTE` = wearable, `ROUTER` = repetidor, `CLIENT` = gateway; `D123`); el gateway solo emite su anuncio al arrancar. Protección térmica local de `D118` con lectura cada 5 s: escalón 1 (≥ 55 °C por 30 s) baja `tx_power` a 17 dBm hasta bajar de 50 °C; escalón 2 (≥ 62 °C por 15 s) envía `ApagadoTermico` y apaga el nodo a los 5 s, salvo con mayday activo (`D129`). Umbrales provisorios hasta T5.3. Probado solo con pruebas nativas (9 de 9 en un arnés local con nanopb y Unity; falta el CI del fork tras el push). **Pendiente en banco:** que el cambio de `tx_power` en RAM llegue a la radio, el apagado real del nRF52840 y la lectura del SHTC3; el selector y la detección de USB de datos siguen abiertos. Con `D123` el tracker del gateway ya no recibe latidos periódicos: un anuncio nuevo con clave pública reemplaza al gateway anterior pasados 195 s (PV).
- [ ] **FW6. Interfaz física, T1.6 (febrero–marzo).** Patrones de vibración o tono, LED y uso con guantes. **Acepta:** el criterio de T1.6 (5 bomberos con guantes lo usan sin instrucciones; T\_cancel y T\_bloqueo validados). Bloquea: B7, G0 y una carcasa que se pueda usar.
- [ ] **FW7. G1 y autonomía (marzo).** 50 maydays de extremo a extremo con el servidor y la interfaz, tráfico de 20 nodos (6 reales + 4 de carga, D22 y D26) y autonomía. Pruebas B-06, B-07 y B-10. **Acepta:** el criterio de G1 en lo que toca al firmware.

Calendario aproximado, dentro de F1 (diciembre a marzo). Inf.

## 9. Decisiones que pide este plan

Aprobadas por el autor el 01-12-2026 y registradas en el Anexo F de la ERS como D69–D73.

1. **P-F1 (D69):** fork propio GPL-3.0 como submódulo `firmware/`, con el código propio en `src/modules/lorabeacon/` (sección 2).
2. **P-F2 (D70):** PlatformIO, entorno `rak4631_lorabeacon`, pruebas nativas en Docker y CI en el fork (sección 3).
3. **P-F3 (D71):** fuente única de `.proto` y vectores en `proto/`; el fork tiene una copia que su prueba nativa verifica (sección 5).
4. **P-F4 (D72):** configuración en `config/nodos/` + `scripts/configurar_nodo.py`; región, preset y nombre del canal fijados al compilar, sin la clave; el firmware limita la potencia a 22 dBm (sección 6).
5. **P-F5 (D73):** compilación de pruebas `LB_PRUEBAS` con disparo del mayday por el serie, nunca en la compilación de operación (sección 7).

## 10. Riesgos

| Riesgo | Efecto | Mitigación |
|---|---|---|
| Pasar a la 2.8 antes de G1 (D21) | Rebase del fork; cambia el node\_id | Pocos archivos de Meshtastic tocados (sección 11); inventario etiqueta ↔ node\_id |
| Compilar y probar en Windows | Las pruebas nativas no corren directo en Windows | Docker o CI con Ubuntu |
| Exactitud del sensor interno del nRF52840 | Mide la temperatura del chip, no la del aire de la carcasa | Se decide en D1; el campo del formato 1 no depende del sensor |
| Forzar saltos en el banco | Sin atenuación, todos se oyen directo y no se prueba el repetidor | Atenuadores o cajas blindadas (sección 7) |
| T1.6 con personas | No se puede hacer sin G0 | Planificar FW6 después de la autorización |

## 11. Desviaciones, hallazgos y archivos de Meshtastic tocados

**Hallazgos previos (01-12-2026, bloque A del chat de firmware):**
- El rol ROUTER deja `rebroadcast_mode` en `CORE_PORTNUMS_ONLY` (corregido en A.4).
- Meshtastic hace 3 envíos con `want_ack`, no 5 (corregido en B2).
- Con `want_response`, el gateway respondería con un NAK.
- La lista de ignorados no sirve para forzar saltos en el banco (sección 7).
- En el RAK4631 el driver ya limita la potencia a 22 dBm; el EIRP depende de la antena de cada modo (sección 6, H.1).

**Archivos de Meshtastic tocados (`lb/2.7.26` @ `335f56491`, base `v2.7.26.54e0d8d`):**

| Archivo | Cambio | Fase |
|---|---|---|
| `version.properties` | Sube `lb = 1` para generar versión `2.7.26-lb.1` (desde `lb = 0` en FW0) | FW0, FW2 |
| `bin/readprops.py` | Soporta clave opcional `lb` en `version.properties` (`short-lb.N`) | FW0 |
| `src/modules/Modules.cpp` | Registra `LoraBeaconModule` bajo `#ifdef LORABEACON` | FW0 |
| `variants/nrf52840/rak4631_lorabeacon/platformio.ini` *(nuevo)* | Entorno `rak4631_lorabeacon` extendiendo `env:rak4631` (`LORABEACON=1`, `ANZ`, `MediumFast`, `"cbpmesh"` sin PSK) | FW0 |
| `variants/nrf52840/rak4631_lorabeacon/variant.h` *(nuevo)* | Hereda `rak4631/variant.h`, reasigna `PIN_BUTTON1 = 31` (`P0.31`/`AIN1`), `PIN_GPS_PPS = 9` (`IO5`), `#undef PIN_BUZZER` y constantes `LB_*` de `D1` | FW0 |
| `src/modules/lorabeacon/` *(actualizado en FW2)* | `lb_core.h`, `lb_codec.{h,cpp}`, `proto/{lorabeacon.proto,formato1.json,lorabeacon.pb.{h,cpp}}`, `LoraBeaconModule.{h,cpp}` (Latido periódico puerto `300`, SHTC3 + fallback `sd_temp_get`, tracker GW, tope 22 dBm) | FW0, FW2 |
| `test/test_lorabeacon/test_main.cpp` *(actualizado en FW2)* | Prueba unitaria nativa Unity: 21/21 vectores de `formato1.json` byte a byte, temperatura, tracker GW, claves PKI y RTC `B-08` | FW0, FW2 |
| `.github/workflows/lorabeacon-ci.yml` *(nuevo)* | CI de compilación `.uf2` y prueba nativa `test_lorabeacon` en rama `lb/2.7.26` | FW0 |

## 12. Pendientes del antiguo chat de firmware (bloques A–E)

Estos códigos (B1, B7, D1…) se citan en las secciones 4, 7 y 8. Venían de `docs/prompt-firmware.md`, que se borró el 22-12-2026 (`D127`, limpieza de documentos obsoletos); el texto completo sigue en el historial de git. Estado al 21-12-2026: **Ver.** donde hay una decisión o un archivo que lo respalda; **PV** donde falta revisarlo contra el fork.

| Código | Pendiente | Estado |
|---|---|---|
| A1 | Número del puerto privado | Resuelto: puerto 300 (`D60`). Ver. |
| A2 | Transporte de la temperatura interna | Resuelto en el latido (`D61`); después `D125` retiró la temperatura de la telemetría final. Ver. |
| A3 | `.proto` de los mensajes propios | Resuelto: `proto/lorabeacon.proto`, hoy Formato 3 (`D62`, `D91`, `D99`, `D125`). Ver. |
| B1 | Mayday que sobrevive a un reinicio: dónde se guarda y el desgaste; si se reinicia con una cancelación sin confirmar, sigue repitiéndola | Abierto, FW3 (`D52`). PV |
| B2 | Fuente de aleatoriedad del `mayday_id` (RNG del nRF52840 o `random()` de Meshtastic) | Abierto, FW3; la sección 4 apunta a `HardwareRNG`. PV |
| B3 | Hora sin fix GNSS: cómo sabe el nodo que no tiene hora válida y envía 0 | Abierto, FW2; prueba B-08. PV |
| B4 | Latido al arrancar, sin esperar T_latido (`D54`) | Incluido en FW2. PV |
| B5 | Inmovilidad con el RAK1904: T_inmóvil = 150 s y los tres valores del estado local (`D55`) | Abierto, FW4. |
| B6 | Botón: T_mayday = 2 s; cancelación con T_cancel = 5 s pasado T_bloqueo = 5 s y después de soltar (`D31`); el pulsador no apaga el equipo (`D103`) | Abierto, FW3; se valida en T1.6. |
| B7 | Patrones de vibración o tono para "mayday enviado", "confirmación recibida" y "mayday cancelado" | Abierto, FW6; decide el autor. |
| C1 | Selector con detección de USB de datos (no solo alimentación) y rol del gateway (`D37`, SW-INT-01) | Abierto, FW5; prueba B-09. |
| C2 | ¿El nodo en modo infraestructura emite su posición GNSS? (`D46`, `D76`) | Abierto, FW5. Con `D99` el gateway la entrega por USB. PV |
| C3 | Batería con alimentación externa (`battery_level = 101`) | Resuelto: `bat_pct = 101` = externa en el Latido (`D99`, `D123`). Ver. |
| D1 | Huecos de hardware de la ficha A.1: sensor de temperatura, botón, indicador y selector | En gran parte cerrado en `especificacion-d1.md` (10-12, retirada; `git show 40c4f58:hardware/rev-a/especificacion-d1.md`); batería cambia por `D118`. PV |
| E1 | Prueba de banco de `D28`: el mayday directo falla sin la clave del gateway y la difusión de respaldo llega | Abierto, FW3. |
| E2 | Configuración versionada de T1.1 (región, potencia, clave fuera del repo, rol, preset, smart broadcast) | Implementada en FW1 (`config/nodos/`, `scripts/configurar_nodo.py`); falta la prueba con 6 nodos. |
| E3 | Vectores de prueba | Resuelto: `proto/vectores/`. Ver. |
