# Plan de desarrollo: LoRa Beacon

Sistema de contabilidad y localización de bomberos con beacons wearables. Proyecto de título (tesis de investigación aplicada, individual, ~12 meses).

Estado al 26-11-2026: checkpoint cerrado, plan listo para partir la Fase 0. Las etiquetas indican la confianza de cada afirmación: **[Verificado]** con fuente, **[Inferencia]** razonamiento propio, **[Evidencia limitada]** pocas fuentes o preprints, **[Por verificar]** dato actual no confirmado.

---

## 1. Objetivo

Diseñar, construir y validar en condiciones reales un wearable **autónomo** que entregue al comandante del incidente (CI):

- **Contabilidad automática** del personal: quién está, desde cuándo, estado y alarmas.
- **Ubicación gruesa**: GNSS en forestal; acceso y piso en estructural.
- **Herramienta RIT de distancia y dirección** para los últimos metros de la búsqueda.

Complementa el SCI y el PASS; nunca los reemplaza.

**Criterio de éxito:** se cumplen H1–H3 y la interfaz obtiene SUS ≥ 70 con comandantes reales. [Inferencia]

### Correcciones que sostienen el diseño

- Meshtastic no usa LoRaWAN: es una malla propia sobre LoRa. [Verificado]
- El GPS no localiza a nadie dentro de una estructura. [Verificado]
- Un radar no rastrea beacons; detecta personas. Para el RIT se usa UWB. [Verificado]
- El intervalo X no es libre: lo limita el tiempo en aire del canal (sección 6.6). [Inferencia]
- Casco descartado: MSA no permite fijar accesorios no autorizados al casco. [Verificado]

## 2. Arquitectura en tres capas

| Capa | Pregunta | Forestal | Estructural |
|---|---|---|---|
| **A. Contabilidad** (siempre disponible) | ¿Quién opera, desde cuándo, está vivo y en movimiento, pidió mayday? | Latido + mayday + inmovilidad por LoRa | Igual, más entrada y salida automática en el **ancla de acceso** |
| **B. Ubicación gruesa** | ¿Dónde aproximadamente? | GNSS | Última posición GNSS + acceso de entrada + piso por barómetro diferencial (H4) |
| **C. Búsqueda RIT** (tipo AirTag) | ¿Hacia dónde camino y a cuántos metros está? | Rara vez necesaria | Lejos: intensidad LoRa + capa B. Cerca: UWB (distancia TWR + ángulo PDoA) |

Transversal: batería, temperatura interna del módulo (también como alerta térmica para el CI), cifrado en canal privado y privacidad de los datos de los voluntarios.

```
[Wearable] --LoRa malla--> [Repetidor(es)] --> [Gateway carro: nodo LoRa USB + laptop/RPi]
   |  \--BLE/UWB--> [Ancla de acceso] --LoRa--> (gateway)          |
   \--UWB (mayday)--> [Receptor RIT de mano]            [Backend Python + SQLite]
                                                              |-- WiFi local --> [Tablet CI: PWA]
                                                              \-- opcional --> [ATAK]
```

## 3. Alcance y requisitos

**Incluye:** wearable propio (PCB), gateway en el carro, interfaz para tablet y laptop, ancla de acceso, receptor RIT, carcasa y ensayos térmicos, validación en entrenamiento y en incidentes reales en modo sombra.

**No incluye:** certificación NFPA o SUBTEL comercial; reemplazo del PASS o de la radio; integración con radios del cuerpo (DMR u otras); dependencia de teléfono o radio; posición absoluta en interiores (PDR, POINTER); datos del ERA MSA G1; voz.

### Requisitos (EARS)

- **R1:** CUANDO un wearable asignado pase T_latido sin enviar estado, EL SISTEMA DEBE marcarlo SIN REPORTE en la interfaz dentro de 5 s.
- **R2:** CUANDO un bombero presione el botón de mayday, EL SISTEMA DEBE mostrar una alarma prioritaria con nombre, última posición y última entrada en menos de 10 s de extremo a extremo.
- **R3:** CUANDO el acelerómetro no detecte movimiento durante T_inmóvil (30 s), EL WEARABLE DEBE enviar una alerta de inmovilidad.
- **R4:** CUANDO un wearable cruce el ancla de acceso, EL SISTEMA DEBE registrar entrada o salida, hora y ancla, y actualizar el conteo de personal en zona de peligro.
- **R5:** CUANDO el wearable se mueva más de 30 m desde el último reporte, EL WEARABLE DEBE enviar su posición respetando T_mín; SI está quieto, cada T_reposo.
- **R6:** CUANDO se active un mayday o el RIT lo solicite, EL WEARABLE DEBE habilitar el respondedor UWB en modo búsqueda.
- **R7:** CUANDO el receptor RIT esté a menos de R_uwb, EL RECEPTOR DEBE mostrar la distancia (0,1 m) y una flecha, y emitir un tono proporcional a la distancia.
- **R8:** CUANDO la temperatura interna supere 60 °C, EL SISTEMA DEBE mostrar una alerta térmica de ese bombero.
- **R9:** CUANDO la batería baje del 20 %, EL SISTEMA DEBE avisar en la interfaz antes del despliegue.
- **R10:** EL SISTEMA DEBE funcionar sin internet ni red celular.
- **R11:** EL SISTEMA DEBE cifrar todo el tráfico en un canal privado; nunca el canal por defecto de Meshtastic.
- **R12:** CUANDO se cierre un incidente, EL SISTEMA DEBE exportar el registro y aplicar la política de retención.
- **R13:** LA INTERFAZ DEBE mostrar a los 20 bomberos en una pantalla de tablet sin desplazamiento, con alarmas visibles a 1 m.
- **R14:** EL WEARABLE DEBE operar de forma autónoma, sin emparejarse a teléfono, radio ni otro equipo.
- **R15:** EL WEARABLE DEBE informar su estado sin pantalla: LED y vibración o tono para enlace OK, batería baja y mayday enviado.
- **R16:** CUANDO se asigne un wearable en el cuartel, EL SISTEMA DEBE permitirlo desde el gateway o la tablet (acercándolo al ancla o con un código), sin app ni cables.

## 4. Supuestos

| Supuesto | Estado |
|---|---|
| 20 bomberos por incidente; compañía de ~70 | Confirmado |
| Distancias: forestal > 200 m; estructural ≤ 50 m (domicilio) y ≤ 100 m (industria) | Confirmado por el usuario; coherente con cuerdas de búsqueda RIT de 61–183 m |
| Wearable autónomo, sin integración con radios | Confirmado |
| Módulo en pechera o arnés del ERA, sin modificar EPP | Asumido, por confirmar con MSA y el fabricante del chaquetón |
| Casa de humo con fuego real; cuartel de 3 pisos | Confirmado |
| Laboratorio de la universidad con horno | Confirmado |
| Autorizaciones (comandancia, ética, consentimiento) antes de la Fase 6 | Asumido |

## 5. Restricciones y límites

**Técnicos y físicos**
- Meshtastic no garantiza entrega de extremo a extremo; la confirmación es solo entre vecinos. [Verificado]
- LoRa pierde ~10 dB por losa; desde subterráneos mucho más. [Evidencia limitada]
- El ángulo UWB es sensible a la orientación de las placas. [Evidencia limitada]
- Las radios probadas por NIST fallaron a 160 °C en menos de 15 min (Clase Térmica II); bajo el traje resistieron más. [Verificado]
- LiFePO4 opera hasta ~60 °C; el descontrol térmico puede empezar entre 70 y 110 °C. [Verificado]
- ULTEM 9085: HDT ~153 °C, uso continuo hasta 170 °C. No basta sola para la Clase II. [Verificado]

**Regulación (Resolución 1985 de SUBTEL y otras)**

| Tema | Regla | Estado |
|---|---|---|
| LoRa 915–928 MHz | ≤ 500 mW radiados con espectro ensanchado (j.3); 1 W en 913–919 y 925–928 (j.4). Meshtastic asigna ANZ a Chile, que trae 1 W por defecto: fijar ≤ 27 dBm EIRP | [Verificado] |
| UWB portátil | De mano, interior o exterior, antenas en la unidad, 3,1–10,6 GHz a −41,3 dBm/MHz | [Verificado] |
| UWB interior | Restringido a recintos cerrados | [Verificado] |
| Wearable y ancla | No calzan limpio en "de mano" ni en "interior" | [Inferencia] |
| Certificación | Obligatoria para comercializar o ceder; ¿prestar prototipos cuenta? | [Por verificar] |
| Permiso experimental | Permiso de Servicios Limitados Experimentales; hasta 60 días hábiles (dato del usuario) | [Por verificar] |
| Datos personales | Ley 21.719 con vigencia al 1-12-2026; postergación en trámite | [Por verificar] |

**Tiempo y equipo:** una persona, ~12 meses, que además es bombero activo (riesgo de doble rol en incidentes).

**Límites de esta investigación:** no se verificó el contenido de NFPA 1970 ni 1407 (de pago), los manuales ANB del curso RIT (sin acceso), los precios de los kits UWB ni el procedimiento de ética de la universidad.

## 6. Decisiones técnicas

| Decisión | Elegido | Descartado | Razón | Base |
|---|---|---|---|---|
| D1 Radio de largo alcance | Meshtastic sobre LoRa 915–928 MHz, región ANZ, ≤ 27 dBm EIRP | LoRaWAN con gateway; MeshCore | Sin infraestructura, malla en quebradas, hardware barato, integración ATAK | [Verificado] |
| D2 Preset e intervalo | MediumFast al inicio; ShortFast con repetidores. Intervalo adaptativo por T_mín | LongFast (satura con 20 nodos) | El canal manda sobre el alcance | [Inferencia] |
| D3 Hardware por etapas | Plataforma de desarrollo RAK WisBlock (RAK4631: nRF52840 + SX1262, mismos chips que la PCB final) + T1000-E sellados para terreno; PCB propia en Fase 5 (módulo RAK4630 recomendado, por confirmar) | PCB desde el inicio; solo T1000-E | Validar la capa A sin quedar bloqueado por hardware | [Inferencia] |
| D4 RIT | UWB: distancia TWR + ángulo PDoA (kits Qorvo DWM3001C y QM33120), activado por mayday | Bluetooth Channel Sounding; intensidad RSSI; WiFi RTT; radar | Mejor puntaje en la matriz; mismo principio que el AirTag | [Verificado] |
| D5 Contabilidad estructural | Ancla de acceso: escaneo BLE + compuerta UWB < 2 m | Registro manual en tablet | Automatiza el procedimiento de contabilidad del SCI | [Inferencia] |
| D6 Software | Python + `meshtastic` + SQLite + PWA local; ATAK opcional | Solo ATAK; nube | Sin internet, UX propia | [Inferencia] |
| D7 Ubicación y carcasa | Pechera o arnés del ERA sin modificar EPP; ULTEM 9085 + aislación (PETG/ASA para prototipos) | Casco (MSA lo prohíbe); PEEK | La protección bajo el traje es la mitigación principal | [Verificado] |
| D8 Ensayos térmicos | Horno de la universidad como ensayo principal; casa de humo como validación | Solo casa de humo | Repetible (Clases I y II de NIST) antes del fuego real | [Inferencia] |

## 7. Modelos y especificaciones

### 7.1 Modelo relacional (SQLite)

| Tabla | Columnas clave |
|---|---|
| `bombero` | id PK, nombre, rol, activo |
| `dispositivo` | node_id PK, tipo (wearable, ancla, rit, repetidor), hw_version |
| `incidente` | id PK, tipo (forestal, estructural, entrenamiento), inicio, fin, modo_sombra |
| `asignacion` | incidente_id, bombero_id, node_id, desde, hasta; UNIQUE(incidente_id, node_id) |
| `evento` | tipo (pos, latido, mayday, inmovil, acceso, termica, bateria), ts_rx, ts_tx, lat, lon, alt_m, presion_hpa, temp_c, bat_pct, rssi, snr, hops, extra JSON; índice (incidente_id, node_id, ts_rx) |
| `acceso` | node_id, ancla_id, sentido (entrada, salida), ts |
| `alarma` | tipo, ts_inicio, ts_ack, ack_por (mide el tiempo hasta el reconocimiento) |

### 7.2 Mensajes

Posición y telemetría por los puertos estándar de Meshtastic. Mayday, inmovilidad, acceso y térmica por un puerto de aplicación privada con protobuf propio, en canal privado. Unidades WGS84, hPa, °C; tiempos en UTC.

### 7.3 Piso por barómetro (H4)

Δh ≈ (P_ancla − P_wearable) × 8,3 m/hPa; piso = redondear(Δh / 3 m). El calor del incendio puede sesgarlo: eso es lo que H4 mide.

### 7.4 Interfaz del CI

Una tarjeta por bombero, con estado por color **y** ícono; contador grande de "en zona de peligro"; alarmas arriba con reconocimiento de un toque; mapa secundario; modo nocturno de alto contraste; cero escritura durante el incidente.

### 7.5 Parámetros iniciales (calibrables)

| Parámetro | Valor |
|---|---|
| T_latido | 60 s |
| T_mín (en movimiento) | ~45 s en MediumFast / ~15 s en ShortFast |
| T_reposo | 300 s |
| T_inmóvil | 30 s |
| R_uwb objetivo | ≥ 15 m a través de 1 muro |
| Alerta térmica | 60 °C |

### 7.6 Intervalo X: capacidad del canal

T_mín = N × ToA × k / U (N nodos, ToA tiempo en aire de un paquete de ~50 bytes, k retransmisiones, U uso máximo del canal).

| Preset | ToA | T_mín con N = 20, k = 3, U = 25 % |
|---|---|---|
| LongFast | ~641 ms | ~154 s |
| MediumFast | ~181 ms | ~43 s |
| ShortFast | ~53 ms | ~13 s |
| ShortTurbo | ~26 ms | ~6 s |

No incluye telemetría ni colisiones: la realidad es peor. [Inferencia] El umbral de 25 % viene de un blog técnico. [Evidencia limitada] Smart broadcast de Meshtastic trae por defecto un mínimo de 30 s y 100 m. [Verificado]

## 8. Fases y tareas

| Fase | Meses | Tipo |
|---|---|---|
| 0 Formalización | Dic–Feb | Formalización |
| 1 Banco y software | Dic–Feb | Núcleo |
| 2 Validación forestal | Feb–Abr | Núcleo |
| 3 Estructural | Mar–Jun | Núcleo |
| 4 RIT UWB | May–Ago | Extensión |
| 5 PCB y térmica | Jun–Sep | Extensión |
| 6 Modo sombra y UX | Ago–Oct | Extensión |
| 7 Cierre | Oct–Nov | Cierre |

### Fase 0: Formalización
- [ ] **0.1 Profesor guía y anteproyecto.** Problema, H1–H4, alcance y no alcance. Acepta: anteproyecto aprobado.
- [ ] **0.2 Ética y autorizaciones.** Comité de ética, consentimiento informado, política de datos, presentación a la comandancia. Acepta: autorización escrita.
- [ ] **0.3 Fabricantes de EPP.** Consulta a MSA y al fabricante del chaquetón sobre fijar el accesorio. Acepta: respuesta archivada.
- [ ] **0.4 Presupuesto y fondos.** Ver `docs/presupuesto/`. Postular a fondo de la universidad. Acepta: planilla y postulación.
- [ ] **0.5 Trámite SUBTEL.** Permiso de Servicios Limitados Experimentales + consulta escrita (wearable no de mano, ancla fija, prestar prototipos). Acepta: respuesta antes de la Fase 2.
- [ ] **0.6 Entrevistas de requisitos.** 2–3 instructores RIT habilitados por la ANB y 2–3 CI, con consentimiento. Acepta: tabla de requisitos trazable.

### Fase 1: Banco y software
- [ ] **1.1 Configurar nodos.** Región ANZ, ≤ 27 dBm EIRP, PSK propio, rol TRACKER, MediumFast, smart broadcast. Acepta: 6 nodos se ven y ninguno usa el canal por defecto.
- [ ] **1.2 Gateway.** `gateway/ingest.py` por serial a la tabla `evento` (esquema en `db/schema.sql`). Acepta: 100 paquetes con RSSI y SNR.
- [ ] **1.3 Motor de estados.** `gateway/estado.py` para R1, R2, R3 y R9. Acepta: `test_estado.py` con eventos simulados pasa.
- [ ] **1.4 Interfaz del CI.** PWA en `web/`: tarjetas, contador, alarmas con reconocimiento de un toque (R13). Acepta: 20 nodos simulados sin desplazamiento en la tablet.
- [ ] **1.5 Banco de capacidad.** Uso del canal real vs fórmula de T_mín. Acepta: informe de error predicho vs medido.
- [ ] **1.6 Interfaz física del wearable.** Mayday manteniendo 2 s, LED y vibración o tono, asignación sin app (R15, R16). Acepta: 5 bomberos con guantes lo usan sin instrucciones.

### Fase 2: Validación forestal
- [ ] **2.1 Mapa de cobertura.** MediumFast vs ShortFast con 0, 1 y 2 repetidores en quebrada. Acepta: mapa de entrega por punto.
- [ ] **2.2 Ejercicio H1.** Ejercicio con el GTO, hasta 20 nodos. Acepta: entrega y antigüedad con intervalos de confianza.

### Fase 3: Estructural
- [ ] **3.1 LoRa en interior.** RSSI, SNR y entrega desde cada piso del cuartel y desde la casa de humo. Acepta: tabla de pérdida por losa.
- [ ] **3.2 Ancla de acceso.** nRF52840 + DWM3001C + barómetro (R4). Acepta: 50 cruces con ≥ 99 % correctos.
- [ ] **3.3 Piso por barómetro (H4).** Estimación en el cuartel de 3 pisos. Acepta: tasa de acierto reportada.
- [ ] **3.4 Caracterización térmica de la casa de humo.** Termocuplas tipo K + datalogger a la altura del pecho, 3 o más ejercicios. Acepta: curvas asociadas a Clases I y II.

### Fase 4: RIT con UWB
- [ ] **4.1 Medición con kits Qorvo.** Distancia y ángulo con línea de vista, 1 y 2 muros, varias orientaciones. Acepta: errores por condición y R_uwb real.
- [ ] **4.2 Receptor RIT.** Firmware y pantalla en `rit/`: flecha, distancia y tono (R7). Acepta: guía a un beacon oculto a 15 m.
- [ ] **4.3 Prueba A/B (H3).** Equipos RIT con y sin receptor, orden aleatorio, casa de humo. Acepta: tiempos con prueba estadística.

### Fase 5: PCB y térmica
- [ ] **5.1 Esquemático y PCB.** KiCad: nRF52840 + SX1262 (o módulo RAK4630) + GNSS + DWM3001C + barómetro + IMU + temperatura; variante de firmware Meshtastic. Acepta: 3 placas pasan las pruebas de la Fase 1.
- [ ] **5.2 Carcasa.** ULTEM 9085 + aislación, montaje en arnés sin modificar EPP. Acepta: sellado probado con chorro de agua y montaje aprobado por la compañía.
- [ ] **5.3 Ensayo térmico en horno.** Muestra de chaquetón, termocuplas, Clase I (100 °C, 25 min) y luego Clase II (160 °C, 15 min), transmitiendo; 3 repeticiones. Acepta: curvas y funcionamiento continuo.
- [ ] **5.3b Validación en casa de humo.** Solo configuraciones que pasaron el horno: sin módulo, módulo sin portador, módulo puesto; corte si > 60 °C internos. Acepta: datos coherentes con el horno.
- [ ] **5.4 Batería.** Autonomía ≥ 12 h con el perfil real. Acepta: consumo medido y autonomía calculada.

### Fase 6: Modo sombra y UX
- [ ] **6.1 Incidentes reales en modo sombra.** Registro automático, observador designado, nadie decide con el sistema. Acepta: N incidentes sin interferencia operativa.
- [ ] **6.2 Evaluación de UX.** 5 o más CI o capitanes, SUS y NASA-TLX en escenario simulado. Acepta: puntajes y cambios aplicados.

### Fase 7: Cierre
- [ ] **7.1 Análisis y redacción.** H1–H4, límites y camino a producto (certificación, fondos). Acepta: tesis entregada.

## 9. Validación

| Hipótesis | Métrica | Escenario | Umbral |
|---|---|---|---|
| H1 Forestal | Entrega de posiciones; antigüedad de la última posición | Terreno de quebrada, 20 nodos | ≥ 95 %; ≤ X |
| H2 Ancla | Coincidencia con el control manual | Entrenamiento estructural | ≥ 99 % |
| H3 RIT | Tiempo de localización, con y sin receptor (A/B) | Casa de humo con fuego real | Reducción significativa |
| H4 Piso | Acierto de piso | Cuartel de 3 pisos | ≥ 90 % |
| R2 Mayday | Latencia de extremo a extremo | Todos | < 10 s |
| UX | SUS y NASA-TLX | Simulación con CI | SUS ≥ 70 |

Motivación citable: según Project Mayday 2021, el 68 % de los oficiales al mando no tenía la contabilidad en su poder al momento de un mayday.

## 10. Riesgos

| Riesgo | Prob. | Impacto | Mitigación | Señal de alerta |
|---|---|---|---|---|
| Alcance excesivo para una persona | Alta | Alto | Núcleo (Fases 1–3) y extensiones (4–6) | Fase 3 atrasada más de 1 mes |
| Sin autorización ética o de la comandancia | Media | Alto | Plan sólido; pasar a solo entrenamiento | Rechazo o demora |
| Doble rol en incidentes | Media | Alto | Registro automático + observador | Distracción reportada |
| SUBTEL interpreta que prestar es ceder | Media | Alto | Consulta escrita + permiso experimental | Respuesta negativa |
| Saturación del canal | Media | Alto | Preset rápido, repetidores, intervalo adaptativo | Uso del canal > 25 % |
| Ángulo UWB inestable | Media | Medio | Distancia como dato principal, ángulo como guía | Saltos > 30° |
| Potencia LoRa fuera de norma (ANZ trae 1 W) | Media | Medio | Fijar potencia en la Tarea 1.1 | Configuración sin revisar |
| Falla térmica de la batería | Baja | Crítico | Horno antes de fuego real, corte a 60 °C | Temperatura interna > 60 °C |

## 11. Pendientes

- Comité de ética de la universidad: en proceso.
- Respuesta de MSA y del fabricante del chaquetón sobre el montaje: en proceso.
- Respuesta de SUBTEL o permiso experimental (Tarea 0.5).
- Sin acceso al curso RIT de la ANB ni a NFPA 1407: se reemplazan con las guías RIC de New Jersey (consistentes con NFPA 1407) y entrevistas a instructores RIT habilitados (Tarea 0.6).
- Confirmar módulo de la PCB (RAK4630), coprocesador UWB (DWM3001C) y host del gateway (laptop en Fase 2, Raspberry Pi 5 en modo sombra).
- Consultar si la universidad imprime en ULTEM o solo filamento estándar.

## 12. Instrucciones para agentes de coding

Ver `CLAUDE.md` en la raíz del repositorio.

## 13. Referencias (consultadas el 26-11-2026)

- ANB, malla curricular 2025–2028 (curso RIT): https://anb.cl/documentos_sitio/43775_Malla_curricular_2025_2028.pdf
- Bomberos de Chile, Guía SCI, Anexo 2 (contabilidad de personal): https://www.bomberos.cl/images/mini_sitio_sno/sci/descargas/Anexo%202%20-%20Procedimientos.pdf
- SUBTEL, Resolución 1985 refundida: https://www.subtel.gob.cl/wp-content/uploads/2019/10/Refundido_Res_1985_de_2017_2_855_2019.pdf
- Meshtastic, configuración de posición: https://meshtastic.org/docs/configuration/radio/position/
- Meshtastic, región LoRa por país: https://meshtastic.org/docs/configuration/region-by-country/
- Meshtastic, presets (blog LongFast): https://meshtastic.org/blog/why-your-mesh-should-switch-from-longfast/
- Meshtastic, plugin ATAK: https://meshtastic.org/docs/software/integrations/integrations-atak-plugin/
- NIST TN 1850, radios a temperatura elevada: https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1850.pdf
- DHS, baterías para equipos de bomberos: https://www.dhs.gov/sites/default/files/2023-07/Batteries%20for%20Firefighting%20Equipment%20TechNote_Final_508.pdf
- Qorvo DWM3001C: https://www.qorvo.com/products/p/DWM3001C
- Margiani et al., AoA y distancia UWB: https://arxiv.org/abs/2312.13672
- DHS, sistema de proximidad UWB para RIT: https://www.dhs.gov/science-and-technology/news/2016/04/15/responder-news-firefighter-accountability-proximity-system
- Tiemann et al., CELIDON (UWB ad hoc): https://cni.etit.tu-dortmund.de/storages/cni-etit/r/Research/Publications/2020/Tiemann_WiMob/Tiemann_WiMob_10_2020.pdf
- MSA, cumplimiento NFPA de cascos: https://blog.msafire.com/performance-and-nfpa-compliance-of-msa-fire-helmets/
- Stratasys, ULTEM 9085: https://stratasys.com/materials/search/ultem9085
- New Jersey, guías de entrenamiento RIC: https://www.nj.gov/dca/divisions/dfs/publications/publication/ref_booklet_12_ric_guidelines.pdf
- Fire Engineering, búsqueda con cuerda: https://www.fireengineering.com/firefighter-training/rope-based-search-techniques/
- Jiang et al., CHI 2004, pantallas para el CI: https://hci.rwth-aachen.de/materials/conferences/CHI2004/1p679.pdf
- Fire Engineering, sistemas de contabilidad (Project Mayday): https://www.fireengineering.com/firefighting/the-success-of-a-good-accountability-system/
- Seeed, T1000-E: https://wiki.seeedstudio.com/t1000_e_intro/
