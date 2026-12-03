> **Copia de trabajo** de la ERS en el repositorio: parte de la exportación de la revisión 235 del 30-11-2026 (doc vivo: https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD).
> Los agentes registran aquí las decisiones que aprueba el autor, y el autor las concilia con el doc vivo. Los cambios aún sin conciliar están marcados "pendiente de conciliar con la ERS viva" en las Revisiones y en H.3.
> La copia omite el diagrama interactivo de arquitectura (sección 5).

# Especificación de Requerimientos del Sistema — LoRa Beacon

Nov 27, 2026 · @prohibido atraparse

## Control del documento

Versión 0.2, borrador para revisión del autor. La portada institucional (formato UNAB) la agrega el autor; este documento parte en el control de versiones.

| Campo | Valor |
| --- | --- |
| Documento | Especificación de Requerimientos del Sistema (hardware y software) |
| Proyecto | LoRa Beacon: contabilidad de personal y búsqueda RIT para bomberos |
| Código | LB-SRS |
| Versión | 0.2 |
| Estado | Borrador: requisitos en estado "propuesto" salvo los marcados "aprobado" |
| Norma de referencia | ISO/IEC/IEEE 29148:2018 (estructura StRS, SyRS, SRS) |
| Autor | Por completar en la portada |
| Profesor guía | Por asignar |
| Documentos relacionados | Hitos por versión y catálogo de tareas, Presupuesto de prototipado, Contexto del proyecto, Traspaso de UI, Traspaso de firmware, Plan del prototipo de la interfaz del CI, Protocolo de nodo no identificado |

**Revisiones**

| Versión | Fecha | Cambio | Autor del cambio |
| --- | --- | --- | --- |
| 0.1 | 27-11-2026 | Primera versión a partir del plan, el presupuesto y las decisiones del 27-11-2026 | Autor, redactado con asistencia de Claude |
| 0.2 | 28-11-2026 | Consolidación con el presupuesto: UWB del wearable solo TWR (PDoA en el receptor), ficha A.2 de la PCB propia, decisiones D17 y D18 | Autor, redactado con asistencia de Claude |
| 0.2 | 29-11-2026 | Resolución de conflictos con el contexto: D24–D29, ficha A.2 de la Rev B y Anexo A renumerado, identidad de equipos en B3, SW-INT-03 y 04, repetidor protegido en V1 | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | Decisiones D31–D36 de la interfaz traducidas a requisitos y parámetros | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | D37 (selector de 2 posiciones; gateway o repetidor según la conexión USB de datos) y D38 (ancla a brainstorming, H2 fuera de la tesis, registro manual de entrada y salida SIS-UBI-08; SIS-UBI-04, HW-UBI-03 y HW-UBI-04 retirados) | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | D39: stack del servidor local y la interfaz (precisa D6); B4 concretado en REST + SSE; dos pendientes nuevos en H.1 | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | D40: app Android para la tablet y navegador en localhost para la laptop, sin certificados ni dominio; SW-UI-01 reescrito; SIS-INT-04 nuevo (pérdida del enlace interfaz–servidor); H.1 ajustado | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | D41: Anexo B3 completo (claves e incidente en evento y alarma; nombre, T\_zona y T\_rastro en incidente; tipos de evento según B2; asignación abierta única por dispositivo; tablas nodo\_historial y bitacora). Coherencia: estado de D5, D6 y D10; SIS-UI-05 aclarado; rutas de documentos sin carpeta | Autor, redactado con asistencia de Claude |
| 0.2 | 30-11-2026 | D42–D46: tolerancia de "sin reporte" (K\_latido, T\_gracia; SIS-CON-01 reescrito), prioridad del estado mostrado, maydays simultáneos apilados, chip "Activar sonido" en la laptop y posición del PM y de los repetidores | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D47–D52 (respuestas del autor en la fase P1 del prototipo): nodo no identificado, mayday sin incidente, sin cierre del incidente con maydays sin cerrar, id aleatorio del mayday con cuatro reglas, contrato de los mensajes propios y mayday que sobrevive a un reinicio. B2 y B3 ajustados; error de B2 (temperatura en DeviceMetrics) anotado en H.1; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D53–D55 (respuestas del autor en la fase P2 del prototipo): fin de la alerta térmica, SIN REPORTE de un wearable que nunca reportó e inmovilidad por el latido como respaldo. SIS-CON-01, SIS-CON-06 y B2 ajustados; dos pendientes nuevos en H.1; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D56 (tiempo desplegado desde que el CI despliega la cuadrilla hasta que la repliega) y D57 (el CI ordena las cuadrillas): SIS-CON-05, SW-UI-06, B3 (orden en cuadrilla; tabla despliegue) y B4 ajustados; un pendiente nuevo en H.1; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D58 (cada despliegue parte de cero y queda registrado con cuadrilla, integrantes, salida, regreso y tiempo total): SIS-CON-05, SW-DAT-03, B3 (tabla despliegue) y B4 ajustados; un pendiente de H.1 resuelto y dos nuevos (despliegue abierto al cierre e incidentes masivos con seguimiento por cuadrilla); pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D59 (respuesta del autor en la fase P3 del prototipo): al cerrar el incidente con cuadrillas desplegadas, el sistema avisa con la hora de despliegue, los integrantes, la tarea y la zona aproximada, y solo con la confirmación del operador cierra el incidente y registra cada cuadrilla replegada a esa hora. B4 ajustado; un pendiente de H.1 resuelto; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D60–D62 (chat de firmware, bloque A): puerto privado 300, temperatura interna en el latido y formato 1 de los mensajes propios (proto/lorabeacon.proto). Correcciones verificadas en el firmware 2.7.26: B2 (temperatura, 3 envíos con want\_ack, tamaños y tiempos en aire) y A.4 (retransmisión del repetidor); SW-ENE-01 reescrito; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D63 (respuesta del autor en la fase P3 del prototipo): desenlazar con motivo obligatorio, aviso y confirmación si el bombero está desplegado o sin reporte, nunca con un mayday sin cerrar; cambio de equipo que conserva al bombero; último usuario en la alarma de un equipo desenlazado. B4 ajustado; pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D64–D68 (revisión de coherencia del autor antes de la fase P4): llegada por bombero, orden de los banners de mayday, contadores de la barra, antigüedad de la posición del mayday por desfase medido y dos precisiones de D63. SIS-CON-04 ajustado; H.1 con un pendiente nuevo (sensor de temperatura) y uno resuelto (traspaso de firmware v0.4); pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D69–D73 (chat de firmware, plan de firmware): fork como submódulo, PlatformIO con integración continua, proto/ como fuente única del contrato, configuración versionada sin la clave y compilación de pruebas. H.1 con un pendiente resuelto y uno nuevo (EIRP por modo); pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 01-12-2026 | D74–D80 (respuestas del autor al cerrar la fase P4 del prototipo): mínimo de integrantes por cuadrilla (aviso sin bloqueo), contadores, posición del PM, protocolo de nodo no identificado aprobado, alto de la lista y gateway virtual con alta de equipos desde el inventario. Tabla 4.1 con N\_mín\_cuadrilla; SW-ASG-05 ajustado; SW-ASG-06 nuevo (117 vigentes); pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 02-12-2026 | D81–D84 (respuestas del autor en la fase P5 del prototipo): acciones de cuadrilla en una tarjeta, nodo sin enlazar con "Enlazar y armar" o "Enlazar y desplegar", marca "ajeno" hasta deshacerla y "Disolver cuadrilla" en B4. Pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 02-12-2026 | D85 (respuesta del autor en la fase P6 del prototipo): mapa offline con OpenStreetMap (Protomaps) y relieve de Mapterhorn (Copernicus GLO-30), curvas de nivel generadas en la interfaz. B4 con mapas y recorridos; H.1: terreno resuelto. Pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 02-12-2026 | D86 (respuesta del autor al cerrar la fase P6 del prototipo): el PM aparece solo con el GNSS del gateway y se corrige con un diálogo al tocar su ícono; la corrección manda. Pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 02-12-2026 | D87 (respuesta del autor al cerrar la fase P6 del prototipo): capa satelital opcional (Sentinel-2, 10 m) con la vista "Mapa / Satélite". B4: fila Mapas offline. Pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Claude |
| 0.2 | 03-12-2026 | D88 (PM sin GNSS del gateway en P7), D89 (arquitectura multipantalla y paneles 1 / 2 / 3 en 1 y 2 pantallas con --lan) y cierre de P7 (SIS-CON-04, SIS-DAT-02, SW-UI-03, SW-DAT-03, SW-DAT-04 y SW-UI-11 marcados Implementado; formato SCI provisorio hasta T0.7). Pendiente de conciliar con la ERS viva | Autor, redactado con asistencia de Antigravity |

**Aprobaciones**

| Rol | Nombre | Fecha | Firma |
| --- | --- | --- | --- |
| Autor |  |  |  |
| Profesor guía |  |  |  |

Regla de versiones: 0.x mientras existan requisitos del núcleo V1 en estado "propuesto"; 1.0 cuando el autor apruebe el núcleo V1. Cada versión agrega una fila a esta tabla y al Anexo H.

## 1. Introducción

### 1.1 Propósito

Este documento fija qué debe cumplir el sistema LoRa Beacon, en hardware y software, de forma verificable e independiente de la plataforma. Es la referencia técnica para construir, probar y evaluar el proyecto de título, y para iteraciones futuras (prototipos comprados, PCB propia, software y presentaciones). Lo leen quien construye y la comisión evaluadora.

### 1.2 Alcance

El sistema entrega al comandante del incidente (CI) contabilidad automática del personal desplegado y, en etapas posteriores, ubicación en estructuras y una herramienta de búsqueda para el equipo RIT. Complementa el Sistema de Comando de Incidentes (SCI) y el PASS; no los reemplaza.

| Versión | Escenario | Contenido | Prioridad |
| --- | --- | --- | --- |
| V1 | Forestal | Wearable, repetidor de campo, gateway, interfaz del CI con mapa, cuadrillas y exportación SCI 211/204 | Primera; base de la tesis (H1, SUS) |
| V2 | Estructural | Registro manual de entrada y salida, piso por barómetro, LoRa en interiores | Etapas finales; dentro de la tesis (H4; H2 retirada, D38) |
| V3 | Búsqueda RIT | Respondedor UWB en el wearable y receptor RIT | Etapas finales; dentro de la tesis (H3) |

Fuera de alcance: integración con radios de la compañía, servicios en la nube, gestión integral del SCI (formularios 201, 202, 205, 206 y otros), certificación comercial del producto y decisiones automáticas sobre el personal.

### 1.3 Definiciones y abreviaturas

| Término | Significado |
| --- | --- |
| CI | Comandante del incidente |
| SCI | Sistema de Comando de Incidentes |
| RIT | Equipo de intervención rápida para rescatar a un bombero |
| PASS | Alarma personal de inmovilidad integrada al equipo del bombero |
| ERA | Equipo de respiración autónoma |
| GTO | Grupo de trabajo operativo forestal de la compañía |
| Nodo base | Hardware común a todos los dispositivos de radio del sistema |
| Modo | Función que cumple un nodo base: wearable (posición nodo), repetidor o gateway (posición infraestructura, según la conexión USB; D37) o receptor RIT (V3) |
| Capacidad | Función abstracta de hardware (radio LoRa, GNSS, acelerómetro, etc.) definida en el Anexo B1 |
| Latido | Mensaje periódico de estado de un nodo |
| Cuadrilla | Grupo de bomberos con un líder y una tarea, armado por el CI |
| EIRP | Potencia isotrópica radiada equivalente (potencia de transmisión + ganancia de antena − pérdidas) |
| Preset | Perfil de modulación de Meshtastic (por ejemplo MediumFast) |
| EARS | Plantilla de redacción de requisitos "CUANDO … EL SISTEMA DEBE …" |
| StRS, SyRS, SRS | Requisitos de partes interesadas, del sistema y del software (ISO/IEC/IEEE 29148) |
| Modo sombra | Operación en incidentes reales en que nadie toma decisiones con el sistema |

### 1.4 Convenciones

**Identificadores.** `NIVEL-DOMINIO-nn`. Un ID nunca se reutiliza; un requisito retirado queda marcado "retirado".

- Niveles: NEC (necesidad), SIS (sistema), HW (hardware), SW (software).
- Dominios: CON contabilidad, UBI ubicación, RIT búsqueda, ASG asignación, UI interfaz, RAD radio, ENE energía, AMB ambiental y físico, REG regulatorio, DAT datos, SEG seguridad de las personas, MNT mantenimiento, INT interfaces.

**Redacción.** Plantilla EARS en español, un requisito por enunciado. DEBE = obligatorio; DEBERÍA = recomendado; PUEDE = opcional.

**Atributos de cada requisito.**

| Atributo | Valores |
| --- | --- |
| Ver. | V1, V2, V3 |
| Verificación | I inspección, A análisis, D demostración, E ensayo |
| Confianza | Ver. verificado con fuente, Inf. inferencia, Lim. evidencia limitada, PV por verificar |
| Estado | Propuesto, Aprobado, Implementado, Verificado |
| Traza | Necesidad (NEC), hipótesis (H1–H4, UX) y tarea del plan |

**Independencia de plataforma.** Los capítulos 3, 4 y 7 nombran capacidades, nunca componentes. Los componentes aparecen solo en el capítulo 6 y en el Anexo A. Cambiar de plataforma es escribir una ficha nueva en el Anexo A.

**Parámetros.** Los valores ajustables tienen nombre y viven en la tabla 4.1; los requisitos los citan por nombre.

## 2. Contexto operacional

Capítulo informativo, no normativo: describe quién usa el sistema y en qué situaciones, para justificar los requisitos.

### 2.1 Partes interesadas

| Actor | Rol frente al sistema |
| --- | --- |
| Comandante del incidente (CI) | Asigna cuadrillas y tareas; usa el mapa para contabilidad y trazabilidad del personal |
| Ayudante general | Apoya al CI operando la interfaz |
| Operador de RF | Instala repetidores y el gateway; vigila el estado de la red |
| Bombero | Porta el wearable; activa el mayday |
| Líder de cuadrilla | Bombero designado líder de su cuadrilla en el sistema |
| Equipo RIT | Busca a un bombero caído (V3) |
| Comandancia | Autoriza el uso en incidentes y entrenamientos |
| Comité de ética de la universidad | Autoriza los ensayos con personas y el tratamiento de datos |
| SUBTEL | Regula el uso del espectro (LoRa y UWB) |
| Fabricantes de EPP (MSA, chaquetón) | Se pronuncian sobre el montaje del accesorio |

### 2.2 Escenarios operacionales

**V1 Forestal (prioritario).** Hasta 20 bomberos de una compañía (\~70 voluntarios) desplegados en terreno abierto o quebradas, a distancias de más de 200 m del puesto de mando. El operador de RF instala uno o más repetidores en un carro o en trípode en zona segura. El gateway queda en el puesto de mando, conectado a una laptop; el CI ve el mapa en la laptop o en una tablet por WiFi local. No hay internet ni red celular asegurada. Los despliegues son largos y sin recambio de ERA.

**V2 Estructural.** Domicilios (≤ 50 m) e industrias (≤ 100 m). El GNSS no sirve en el interior: la ubicación combina el último fix exterior, el registro manual de entrada y salida en la tablet y el piso por barómetro diferencial. Pruebas en el cuartel de 3 pisos y la casa de humo con fuego real.

**V3 Búsqueda RIT.** Ante un mayday, el equipo RIT se acerca con la intensidad de la señal LoRa y la última ubicación, y recorre los últimos metros con un receptor que muestra distancia y dirección (UWB).

### 2.3 Supuestos y dependencias

- La compañía opera con el SCI oficial de Bomberos de Chile; el sistema se suma a ese procedimiento.
- La disciplina de los bomberos asegura el modo correcto de cada nodo (interruptor tapado y marcado).
- Los mapas de la jurisdicción y de la zona de apoyo se descargan antes de su uso. La laptop del servidor local y sus cargadores ya existen en el puesto de mando (29-11-2026).
- Dependencias externas: autorización de la comandancia y del comité de ética, respuesta de MSA y del fabricante del chaquetón, permiso experimental de SUBTEL para UWB (V3) fuera del laboratorio.
- El wearable es un accesorio autónomo: no se empareja a teléfonos ni radios.

## 3. Requisitos de las partes interesadas (StRS)

Las necesidades dicen qué quiere cada actor, en sus términos. Cada requisito del sistema traza a al menos una necesidad (Anexo D).

| ID | Actor | Necesidad | Ver. |
| --- | --- | --- | --- |
| NEC-01 | CI | Saber en todo momento quién está desplegado, desde cuándo y si reporta actividad reciente | V1 |
| NEC-02 | CI | Enterarse de inmediato de un mayday o de un bombero inmóvil, con su última ubicación | V1 |
| NEC-03 | CI | Ver en un mapa dónde está aproximadamente cada bombero&#32; | V1 |
| NEC-04 | CI | Armar cuadrillas, designar líder y asignar tareas sin que el sistema bloquee la operación | V1 |
| NEC-05 | CI | Contar con el registro de llegadas y asignaciones del incidente sin escribirlo dos veces (SCI 211 y 204) | V1 |
| NEC-06 | Ayudante general | Operar la interfaz de forma intuitiva, sin capacitación extensa | V1 |
| NEC-07 | Operador de RF | Instalar repetidores rápido y ver su estado (batería, alimentación, señal) | V1 |
| NEC-08 | Bombero | Portar el dispositivo sin modificar el EPP ni sumar tareas, y pedir ayuda con guantes | V1 |
| NEC-09 | Bombero | Que el dispositivo no agregue un riesgo (térmico, de batería o de enganche) | V1 |
| NEC-10 | Todos | Que el sistema funcione sin internet ni red celular | V1 |
| NEC-11 | Comandancia y comité de ética | Que los datos personales se traten y retengan según política y ley | V1 |
| NEC-12 | SUBTEL / autor | Operar dentro de la norma de espectro | V1 |
| NEC-13 | CI | Saber quién entró y salió de una estructura | V2 |
| NEC-14 | CI / RIT | Saber en qué piso está un bombero | V2 |
| NEC-15 | RIT | Llegar a un bombero caído con distancia y dirección en los últimos metros | V3 |
| NEC-16 | Autor | Medir las hipótesis H1–H4 y la usabilidad con datos registrados por el sistema | V1–V3 |

## 4. Requisitos del sistema (SyRS)

La especificación tiene 117 requisitos vigentes: 58 del sistema (este capítulo), 22 de hardware y 37 de software (SW-CON-04, SIS-UBI-04, HW-UBI-03 y HW-UBI-04 están retirados); 100 son de V1, 9 de V2 y 8 de V3. Los R1–R16 del plan se conservan con nuevo ID (Anexo E) y quedan "Aprobado (plan)"; los nuevos quedan "Propuesto".

### 4.1 Parámetros

| Parámetro | Valor inicial | Fuente | Conf. |
| --- | --- | --- | --- |
| T\_latido | 60 s | Plan | Inf. |
| K\_latido (latidos perdidos tolerados antes de SIN REPORTE) | 2 | Autor (D42); se valida con la pérdida medida en T1.5 y T2.1 | Inf. |
| T\_gracia (margen de llegada sobre K\_latido × T\_latido) | 15 s | Autor (D42); se valida con la pérdida medida en T1.5 y T2.1 | Inf. |
| T\_reposo | 300 s | Plan | Inf. |
| T\_mín (intervalo mínimo por bombero) | \~43 s con MediumFast; se recalcula por preset | Plan, Anexo C | Inf. |
| D\_mov (movimiento que dispara posición) | 12 m | Autor (R5 decía 30 m) | Inf. |
| T\_inmóvil | 150 s | Autor (R3 decía 30 s) | Inf. |
| T\_mayday (pulsación sostenida) | 2 s | Plan (tarea 1.6) | Inf. |
| T\_zona (alerta de tiempo en zona) | Lo fija el CI por incidente | Autor | — |
| T\_rastro (recorrido visible) | 30 min por defecto; el CI elige 30 min, 1 h, 3 h o todo. Solo limita lo dibujado: el registro guarda todo el incidente (SIS-DAT-03) | Autor (29-11) | — |
| T\_tel (telemetría de batería) | 300 s wearable; 600 s repetidor | Propuesta | PV |
| U\_term (alerta térmica interna) | 60 °C | Plan (R8) | Ver. |
| B\_baja | 20 % | Plan (R9) | Inf. |
| U\_canal (uso máximo del canal) | 25 % | Plan (blog técnico) | Lim. |
| EIRP\_máx | 27 dBm | SUBTEL, Res. 1985 | Ver. |
| M\_desv (margen de desvanecimiento) | 5 dB | Hernández Ortiz et al. 2026 | Lim. |
| M\_obst (margen por concreto, V2) | 10–15 dB | Hernández Ortiz et al. 2026 | Lim. |
| R\_uwb (V3) | ≥ 15 m a través de 1 muro | Plan | PV |
| N\_bomberos | 20 por incidente | Contexto operativo | Ver. |
| T\_cancel (pulsación que cancela un mayday) | 5 s | Autor (D31); por validar en T1.6 | PV |
| T\_bloqueo (desde la activación, sin aceptar cancelación) | 5 s | Autor (D31); por validar en T1.6 | PV |
| N\_mín\_cuadrilla (integrantes mínimos de una cuadrilla) | 5 | Autor (D74); por validar con el CI (GTO) | PV |

### 4.2 Contabilidad (CON)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-CON-01 | CUANDO un wearable asignado pase K\_latido × T\_latido + T\_gracia sin enviar estado, EL SISTEMA DEBE marcarlo SIN REPORTE en la interfaz dentro de 5 s. Desde el primer segundo, la interfaz DEBE mostrar la antigüedad de su último contacto. Un wearable asignado del que aún no llega ningún paquete está SIN REPORTE desde el primer momento (D54). | V1 | E | Inf. | Aprobado (plan; ajustado 30-11, D42, y 01-12, D54) | NEC-01; T1.3 |
| SIS-CON-02 | CUANDO un bombero active el mayday, EL SISTEMA DEBE mostrar una alarma prioritaria con nombre, cuadrilla, última posición (y, en V2, la última entrada del registro manual, SIS-UBI-08) en menos de 10 s de extremo a extremo. | V1 | E | Inf. | Aprobado (plan) | NEC-02; T1.3, T2.2 |
| SIS-CON-03 | CUANDO el wearable no detecte movimiento durante T\_inmóvil, EL WEARABLE DEBE enviar una alerta de inmovilidad. | V1 | E | Inf. | Aprobado (plan) | NEC-02; T1.3 |
| SIS-CON-04 | CUANDO un bombero reporte por primera vez en un incidente abierto, con cualquiera de sus equipos, EL SISTEMA DEBE registrar su llegada con hora; la primera recepción de cada nodo se registra aparte (D64). | V1 | D | Inf. | Implementado (ajustado 01-12, D64) | NEC-05; D64 |
| SIS-CON-05 | EL SISTEMA DEBE mostrar, por bombero, el tiempo desplegado desde que el CI despliega su cuadrilla (o desde que entra a una cuadrilla ya desplegada) hasta que la repliega; cada despliegue parte de cero. CUANDO supere T\_zona, DEBE alertar al CI (D56, D58). | V1 | D | — | Propuesto (ajustado 01-12, D56 y D58) | NEC-01; D56; D58 |
| SIS-CON-06 | CUANDO la temperatura interna de un wearable supere U\_term, EL SISTEMA DEBE mostrar una alerta térmica de ese bombero, hasta que una lectura posterior no supere U\_term (D53). | V1 | E | Ver. | Aprobado (plan; ajustado 01-12, D53) | NEC-09; T5.3 |
| SIS-CON-07 | CUANDO la batería de un nodo baje de B\_baja, EL SISTEMA DEBE avisar en la interfaz antes del despliegue y DEBERÍA avisar también durante el incidente. | V1 | D | Inf. | Aprobado (plan) | NEC-07; T1.3 |
| SIS-CON-08 | EL SISTEMA DEBE mostrar el modo de cada nodo (wearable, repetidor, gateway) según lo informe el propio nodo. | V1 | D | Inf. | Propuesto | NEC-07 |
| SIS-CON-09 | CUANDO un operador reconozca una alarma, EL SISTEMA DEBE registrar la hora y el perfil de quien la reconoció. | V1 | D | Inf. | Propuesto | NEC-16 |
| SIS-CON-10 | CUANDO el gateway reciba la cancelación de un mayday, EL SISTEMA DEBE mostrarlo como "cancelado por bombero" sin retirarlo y registrar la hora y el equipo que lo canceló; un mayday cancelado solo se cierra según SIS-CON-11. | V1 | D | Inf. | Aprobado (decisión 30-11) | NEC-02, NEC-16; D31 |
| SIS-CON-11 | CUANDO un operador cierre un mayday (activo, reconocido o cancelado por bombero), LA INTERFAZ DEBE exigir que elija "Confirmado por" (radiofrecuencia, visual, por compañero u otro con texto obligatorio) antes de habilitar el botón "Emergencia superada", única forma de cerrarlo, y EL SISTEMA DEBE registrar hora, perfil y vía de confirmación. Reconocer la alarma (SIS-CON-09) no la cierra. | V1 | D | Inf. | Aprobado (decisión 30-11) | NEC-02, NEC-16; D31 |

### 4.3 Ubicación (UBI)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-UBI-01 | CUANDO el wearable se mueva más de D\_mov desde el último reporte, EL WEARABLE DEBE enviar su posición respetando T\_mín; SI está quieto, cada T\_reposo. | V1 | E | Inf. | Aprobado (plan) | NEC-03; H1; T2.2 |
| SIS-UBI-02 | EL SISTEMA DEBE mostrar la antigüedad de la última posición de cada bombero. | V1 | D | Inf. | Propuesto | NEC-03 |
| SIS-UBI-03 | EL SISTEMA DEBE mostrar el recorrido de cada bombero durante T\_rastro. | V1 | D | Inf. | Propuesto | NEC-03 |
| SIS-UBI-04 | CUANDO un wearable cruce el ancla de acceso, EL SISTEMA DEBE registrar entrada o salida, hora y ancla, y actualizar el conteo de personal en zona de peligro, con ≥ 99 % de cruces correctos. | V2 | E | Inf. | Retirado (D38) | NEC-13; H2; T3.2 |
| SIS-UBI-05 | EL SISTEMA DEBE estimar el piso de cada bombero dentro de una estructura por barómetro diferencial, con ≥ 90 % de acierto. | V2 | E | Lim. | Propuesto | NEC-14; H4; T3.3 |
| SIS-UBI-06 | MIENTRAS un bombero esté dentro de una estructura, EL SISTEMA DEBE mostrar su última posición exterior, su último acceso y su piso estimado. | V2 | D | Inf. | Propuesto | NEC-13, NEC-14 |
| SIS-UBI-07 | EL SISTEMA DEBE mostrar y exportar las coordenadas en UTM con datum WGS-84, incluida la última posición de la alarma de mayday; la zona UTM y la cantidad de dígitos se fijan tras validarlas con el GTO. | V1 | I | PV | Aprobado (decisión 30-11) | NEC-03; D36; T0.7 |
| SIS-UBI-08 | CUANDO un bombero entre o salga de una estructura, LA INTERFAZ DEBE permitir registrar a mano la entrada o salida, con hora, acceso y perfil de quien registra, y actualizar el conteo de personal en zona de peligro (D38). | V2 | D | Inf. | Aprobado (decisión 30-11) | NEC-13; D38 |

### 4.4 Búsqueda RIT (RIT)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-RIT-01 | CUANDO se active un mayday o el RIT lo solicite, EL WEARABLE DEBE habilitar el respondedor UWB en modo búsqueda. | V3 | D | Inf. | Aprobado (plan) | NEC-15; T4.2 |
| SIS-RIT-02 | CUANDO el receptor RIT esté a menos de R\_uwb, EL RECEPTOR DEBE mostrar la distancia (resolución 0,1 m) y una flecha, y emitir un tono proporcional a la distancia. | V3 | E | Lim. | Aprobado (plan) | NEC-15; H3; T4.2 |
| SIS-RIT-03 | CUANDO haya un mayday, EL RECEPTOR DEBE mostrar la última posición y la intensidad de señal LoRa del wearable para la aproximación. | V3 | D | Inf. | Propuesto | NEC-15 |
| SIS-RIT-04 | EL SISTEMA DEBE reducir el tiempo de localización del RIT frente a la búsqueda sin receptor, con diferencia estadísticamente significativa. | V3 | E | Inf. | Aprobado (plan) | NEC-15; H3; T4.3 |

### 4.5 Radio (RAD)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-RAD-01 | EL SISTEMA DEBE cifrar todo el tráfico en un canal privado; nunca en el canal por defecto de Meshtastic. | V1 | I | Ver. | Aprobado (plan) | NEC-11; T1.1 |
| SIS-RAD-02 | EL SISTEMA DEBE entregar al gateway ≥ 95 % de las posiciones enviadas en escenario forestal con hasta N\_bomberos wearables. | V1 | E | Inf. | Aprobado (plan) | NEC-03; H1; T2.2 |
| SIS-RAD-03 | EL SISTEMA DEBE mantener el uso del canal bajo U\_canal con N\_bomberos wearables, los repetidores y el gateway. | V1 | A, E | Lim. | Propuesto | NEC-01; T1.5 |
| SIS-RAD-04 | EL SISTEMA DEBE diseñar cada enlace con un margen de al menos M\_desv sobre la sensibilidad del preset (V1) y M\_desv + M\_obst en interiores (V2). | V1, V2 | A | Lim. | Propuesto | NEC-03; Anexo C |

### 4.6 Interfaz y usabilidad (UI)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-UI-01 | LA INTERFAZ DEBE mostrar a los N\_bomberos en una pantalla de tablet sin desplazamiento, con alarmas visibles a 1 m. | V1 | D | Inf. | Aprobado (plan) | NEC-01, NEC-06; T1.4 |
| SIS-UI-02 | LA INTERFAZ DEBE obtener una puntuación SUS ≥ 70 con 5 o más CI o capitanes en escenario simulado. | V1 | E | Inf. | Aprobado (plan) | NEC-06; UX; T6.2 |
| SIS-UI-03 | EL WEARABLE DEBE informar su estado sin pantalla: LED y vibración o tono para enlace OK, batería baja y mayday enviado. | V1 | D | Inf. | Aprobado (plan) | NEC-08; T1.6 |
| SIS-UI-04 | EL WEARABLE DEBE activar el mayday con una pulsación sostenida de T\_mayday, operable con guantes. | V1 | E | Inf. | Propuesto | NEC-02, NEC-08; T1.6 |
| SIS-UI-05 | CUANDO se asigne un wearable en el cuartel o en el incidente, EL SISTEMA DEBE permitirlo desde el gateway o la tablet (con un código), sin app de teléfono ni cables. | V1 | D | Inf. | Aprobado (plan) | NEC-08; T1.6 |
| SIS-UI-06 | CUANDO un mayday esté activo, hayan pasado T\_bloqueo desde su activación y se haya soltado el botón, EL WEARABLE DEBE aceptar una nueva pulsación sostenida de T\_cancel como cancelación y enviarla al gateway, también si el mayday ya fue reconocido. La pulsación que activó el mayday NO DEBE cancelarlo, aunque dure más de T\_cancel. | V1 | E | PV | Aprobado (decisión 30-11) | NEC-02, NEC-08; D31; T1.6 |

### 4.7 Interfaces y autonomía (INT)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-INT-01 | EL SISTEMA DEBE funcionar sin internet ni red celular. | V1 | D | Ver. | Aprobado (plan) | NEC-10 |
| SIS-INT-02 | EL WEARABLE DEBE operar de forma autónoma, sin emparejarse a teléfono, radio ni otro equipo. | V1 | I | Ver. | Aprobado (plan) | NEC-08 |
| SIS-INT-03 | CUANDO se pierda la conexión entre el nodo gateway y el servidor local, EL SISTEMA DEBE indicarlo en la interfaz dentro de 5 s y reanudar la ingesta al reconectar sin perder eventos ya almacenados. | V1 | E | Inf. | Propuesto | NEC-01 |
| SIS-INT-04 | CUANDO la interfaz pierda la conexión con el servidor local, LA INTERFAZ DEBE indicarlo dentro de 5 s con el tiempo transcurrido, en un aviso distinto del de SIS-INT-03, marcar como antiguos los datos que siguen en pantalla y, al reconectarse sola, traer las actualizaciones pendientes. | V1 | E | Inf. | Propuesto | NEC-01, NEC-10; D40 |

### 4.8 Datos (DAT)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-DAT-01 | CUANDO se cierre un incidente, EL SISTEMA DEBE exportar el registro y aplicar la política de retención. | V1 | D | Inf. | Aprobado (plan) | NEC-11 |
| SIS-DAT-02 | CUANDO se cierre un incidente, EL SISTEMA DEBE exportar el control de recursos (llegadas) y las asignaciones en el formato de los formularios SCI 211 y SCI 204 que usa Bomberos de Chile. | V1 | I | PV | Implementado (decisión 27-11; formato provisorio CONAFOR hasta T0.7) | NEC-05 |
| SIS-DAT-03 | EL SISTEMA DEBE registrar cada evento recibido con hora de envío y de recepción, RSSI, SNR y saltos, para medir las hipótesis. | V1 | I | Ver. | Propuesto | NEC-16 |
| SIS-DAT-04 | EL SISTEMA DEBE tratar los datos personales de los voluntarios con consentimiento informado, datos mínimos y la política aprobada por el comité de ética. | V1 | I | PV | Propuesto | NEC-11; T0.2 |

### 4.9 Seguridad de las personas (SEG)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-SEG-01 | MIENTRAS el sistema opere en modo sombra, LA INTERFAZ DEBE indicarlo de forma permanente, y nadie toma decisiones operativas con él. | V1 | I | Inf. | Aprobado (plan) | NEC-09; T6.1 |
| SIS-SEG-02 | EL WEARABLE DEBE montarse sin modificar el EPP ni el ERA, en una ubicación aprobada por la compañía. El montaje forestal se definirá con voluntarios y líderes del GTO y con las autoridades del cuerpo; la mochila de hidratación (tipo Camelbak) que usan los bomberos forestales es una opción por verificar. | V1 | I | PV | Propuesto | NEC-08; T0.3, T5.2 |
| SIS-SEG-03 | EL WEARABLE DEBE cortar la carga y avisar CUANDO la temperatura interna supere U\_term. | V2 | E | Ver. | Propuesto | NEC-09; T5.3b |
| SIS-SEG-04 | EL WEARABLE NO DEBE presentar partes salientes que puedan engancharse en vegetación o estructuras. | V1 | I | Inf. | Propuesto | NEC-09 |

### 4.10 Ambientales y físicos (AMB)

Valores propuestos en la v0.1 y aprobados por el autor el 27-11-2026; no vienen de una norma.

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-AMB-01 | EL WEARABLE DEBE operar entre −5 °C y +50 °C de ambiente. | V1 | E | — | Aprobado (autor) | NEC-09 |
| SIS-AMB-02 | EL WEARABLE Y EL REPETIDOR DEBEN resistir un chorro de agua sin dejar de operar (equivalente a IP65). | V2 | E | — | Aprobado (autor) | NEC-09; T5.2 |
| SIS-AMB-03 | EL WEARABLE DEBERÍA pesar 150 g o menos con batería y carcasa. | V1 | I | — | Aprobado (autor) | NEC-08 |
| SIS-AMB-04 | EL WEARABLE DEBE seguir operando tras una caída de 1,5 m sobre superficie dura. | V1 | E | — | Aprobado (autor) | NEC-09 |
| SIS-AMB-05 | EL WEARABLE, BAJO EL CHAQUETÓN, DEBE seguir transmitiendo durante los ensayos de Clase I (100 °C, 25 min) y Clase II (160 °C, 15 min) de NIST. | V2 | E | Ver. | Aprobado (plan) | NEC-09; T5.3 |

### 4.11 Energía (ENE)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-ENE-01 | EL WEARABLE DEBE operar al menos 12 h con el perfil real de mensajes. | V1 | A, E | Inf. | Aprobado (plan) | NEC-08; T5.4 |
| SIS-ENE-02 | EL REPETIDOR DEBE operar al menos 4 h con su batería y de forma continua con 12 V del carro. | V1 | E | — | Aprobado (autor) | NEC-07 |
| SIS-ENE-03 | CADA NODO DEBE informar nivel de batería y si está con alimentación externa cada T\_tel. | V1 | D | Ver. | Propuesto | NEC-07 |

### 4.12 Regulatorios (REG)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-REG-01 | CADA combinación de radio y antena DEBE declarar su EIRP calculado con la potencia medida, y este DEBE ser ≤ EIRP\_máx en 915–928 MHz. | V1 | A, I | Ver. | Propuesto | NEC-12; T1.1 |
| SIS-REG-02 | EL SISTEMA NO DEBE emitir UWB fuera del laboratorio sin el permiso experimental de SUBTEL. | V3 | I | Ver. | Aprobado (plan) | NEC-12; T0.5 |
| SIS-REG-03 | EL SISTEMA DEBE cumplir la Ley 21.719 de protección de datos personales según su vigencia. | V1 | I | PV | Propuesto | NEC-11 |

### 4.13 Mantenimiento (MNT)

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-MNT-01 | Cambiar de plataforma de hardware NO DEBE requerir modificar los requisitos de los capítulos 3, 4 y 7; solo una ficha nueva del Anexo A. | V1 | I | — | Aprobado (autor) | Principio rector |
| SIS-MNT-02 | LA CONFIGURACIÓN de todos los nodos DEBE reproducirse desde un archivo versionado. | V1 | D | Inf. | Propuesto | T1.1 |
| SIS-MNT-03 | EL FIRMWARE DEBERÍA actualizarse sin abrir la carcasa. | V1 | D | Inf. | Propuesto | — |

## 5. Arquitectura de referencia

Capítulo informativo. En V1 la información va del wearable a la interfaz pasando por cuatro piezas, y cada paso está definido por un contrato del Anexo B.

&#91;embedded content: arquitectura V1 · 4 piezas en cadena, 2 más en etapas finales\]

El wearable reporta por la malla, el repetidor extiende el alcance y el gateway entrega al servidor local, que alimenta la interfaz. El barómetro (V2) y el receptor RIT (V3) se suman a la misma malla sin cambiar los contratos; el ancla pasó a brainstorming (D38).

## 6. Requisitos de hardware

Todo el hardware de radio parte de un nodo base común; cada modo agrega lo suyo. Los requisitos nombran capacidades (Anexo B1); la implementación concreta de cada plataforma está en el Anexo A.

### 6.1 Nodo base (todas las versiones)

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-RAD-01 | EL NODO BASE DEBE contar con radio LoRa en 915–928 MHz, potencia configurable y compatible con los presets de Meshtastic. | V1 | I | Ver. | Aprobado (autor) |
| HW-UBI-01 | EL NODO BASE DEBE contar con receptor GNSS. | V1 | I | Ver. | Aprobado (autor) |
| HW-CON-01 | EL NODO BASE DEBE contar con acelerómetro capaz de detectar inmovilidad. | V1 | E | Ver. | Aprobado (autor) |
| HW-SEG-01 | EL NODO BASE DEBE medir su temperatura interna con resolución de 1 °C o mejor. | V1 | E | Inf. | Propuesto |
| HW-UI-01 | EL NODO BASE DEBE tener un botón operable con guantes. | V1 | E | Inf. | Propuesto |
| HW-UI-02 | EL NODO BASE DEBE tener indicador luminoso y vibración o tono. | V1 | I | Inf. | Aprobado (plan) |
| HW-ENE-01 | EL NODO BASE DEBE tener batería recargable con medición de nivel. | V1 | I | Ver. | Propuesto |
| HW-INT-01 | EL NODO BASE DEBE tener un selector físico de modo, tapado y marcado, con dos posiciones: nodo (wearable) e infraestructura (D37). | V1 | I | — | Aprobado (autor) |
| HW-INT-02 | EL NODO BASE DEBE tener un puerto USB para conexión al servidor local, configuración y firmware. | V1 | I | Ver. | Propuesto |
| HW-UBI-02 | EL NODO BASE DEBE admitir un barómetro. | V2 | I | Ver. | Aprobado (autor) |
| HW-RIT-01 | EL NODO BASE DEBE admitir un módulo UWB con medición de distancia (TWR); el ángulo (PDoA) lo mide solo el receptor RIT (HW-RIT-02). | V3 | I | Ver. | Aprobado (plan) |

### 6.2 Por modo

**Wearable**

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-ENE-02 | LA BATERÍA DEL WEARABLE DEBE dimensionarse para SIS-ENE-01 con el consumo medido. | V1 | A | Inf. | Propuesto |
| HW-AMB-01 | LA CARCASA DEL WEARABLE DEBE cumplir SIS-AMB-01, 03 y 04 y, en V2, SIS-AMB-02 y 05. | V1 | E | PV | Propuesto |
| HW-SEG-02 | EL MONTAJE DEL WEARABLE DEBE cumplir SIS-SEG-02 y SIS-SEG-04. | V1 | I | PV | Propuesto |

**Repetidor de campo**

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-RAD-02 | EL REPETIDOR DEBE usar una antena omnidireccional externa con conector tipo N y cable corto, con ganancia tal que cumpla SIS-REG-01. | V1 | A, I | Ver. | Propuesto |
| HW-RAD-03 | EL REPETIDOR DEBERÍA instalarse con la antena a 3 m o más de altura, separada al menos 1 m de las antenas de radio del carro. | V1 | E | Inf. | Propuesto |
| HW-RAD-04 | EL REPETIDOR PUEDE incluir un filtro de 915 MHz en la entrada si las pruebas muestran interferencia de las radios del carro. | V1 | E | PV | Propuesto |
| HW-ENE-03 | EL REPETIDOR DEBE aceptar 12 V del carro y batería propia para SIS-ENE-02. | V1 | E | — | Aprobado (autor) |
| HW-AMB-02 | EN V1, EL REPETIDOR DEBE instalarse protegido (dentro del carro o bajo techo, con solo la antena afuera) y en trípode solo con buen tiempo; EN V2, DEBE montarse en el techo del carro (base magnética) o en trípode y cumplir SIS-AMB-02 (D29). | V1 | D | Inf. | Propuesto |

**Gateway y servidor local**

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-INT-03 | EL NODO GATEWAY DEBE conectarse por USB al servidor local y alimentarse por él, con antena externa como la del repetidor. | V1 | D | Inf. | Propuesto |
| HW-INT-04 | EL SERVIDOR LOCAL (laptop) DEBE tener USB, poder ofrecer una red WiFi local y operar con batería o 12 V durante todo el incidente. | V1 | D | Inf. | Propuesto |

**Ancla de acceso (V2)** — retirada a brainstorming el 30-11-2026 (D38); sus requisitos quedan como retirados.

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-UBI-03 | EL ANCLA DEBE detectar el paso de un wearable por un acceso y su sentido (entrada o salida), a menos de 2 m. | V2 | E | Inf. | Retirado (D38) |
| HW-UBI-04 | EL ANCLA DEBERÍA ser un nodo base en modo ancla, con BLE y UWB. | V2 | I | Inf. | Retirado (D38) |

**Receptor RIT (V3)**

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| HW-RIT-02 | EL RECEPTOR RIT DEBE tener UWB con TWR y PDoA, pantalla legible con guantes y tono audible con ERA puesto. | V3 | E | Inf. | Propuesto |

### 6.3 Etapas de hardware

| Etapa | Plataforma | Carcasa | Uso |
| --- | --- | --- | --- |
| Rev A: prototipo comprado | Kit WisBlock (ficha A.1) | PETG o ASA impreso; caja comercial IP67 para el modo sombra forestal (D25) | V1 completa: banco, cobertura y ejercicio H1 |
| Rev A extendida | WisBlock + barómetro + UWB por cable | PETG o ASA | V2 y V3 en laboratorio, cuartel y casa de humo |
| Rev B: base propia | Base propia con módulos WisBlock, energía LiFePO4 y DWM3001C (ficha A.2) | Por escenario (D25): caja comercial IP67 en forestal; ULTEM 9085 + aislación en estructural | Validar energía, UWB integrado y montaje; plataforma final de la tesis, con los ensayos térmicos T5.3 y T5.3b (D23); modo sombra solo con carcasa resistente (D24) |
| Rev C: PCB propia | Ficha A.3: todos los chips en una placa (KiCad) | ULTEM 9085 + aislación | Trabajo futuro (D23) |

## 7. Requisitos de software

El software tiene tres piezas: el firmware de los nodos, la ingesta con el motor de estados en el servidor local y la interfaz web local. Se comunican solo por los contratos del Anexo B.

### 7.1 Firmware de los nodos

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| SW-RAD-01 | EL FIRMWARE DEBE basarse en Meshtastic y conservar compatibilidad de protocolo con nodos Meshtastic estándar. | V1 | D | Inf. | Propuesto |
| SW-RAD-02 | EL FIRMWARE DEBE configurarse con región ANZ, canal privado con clave propia, preset del Anexo C y potencia que cumpla SIS-REG-01. | V1 | I | Ver. | Aprobado (plan) |
| SW-INT-01 | AL ARRANCAR, EL FIRMWARE DEBE leer el selector de modo, aplicar el rol que corresponde (Anexo A.4) e informar el modo en cada latido. En la posición infraestructura, DEBE actuar como gateway mientras tenga una conexión USB de datos con el servidor local y como repetidor en caso contrario; la sola alimentación por USB no lo hace gateway (D37). | V1 | D | PV | Propuesto |
| SW-CON-01 | EL FIRMWARE DEBE detectar la inmovilidad con el acelerómetro y generar el evento de SIS-CON-03. | V1 | E | PV | Propuesto |
| SW-CON-02 | CUANDO se active el mayday, EL FIRMWARE DEBE enviarlo como mensaje directo al nodo gateway con confirmación de extremo a extremo (want\_ack) y avisar al bombero por vibración o tono al recibirla; si no llega tras los reintentos de Meshtastic, DEBE repetirlo cada T\_latido hasta la confirmación. Además, DEBE difundir el mayday en el canal privado como respaldo (D28). El wearable aprende el node\_id y la clave pública del gateway cuando este los anuncia al abrir el incidente (D27). | V1 | E | Ver. | Propuesto |
| SW-UBI-01 | EL FIRMWARE DEBE enviar posiciones según SIS-UBI-01. | V1 | E | Inf. | Aprobado (plan) |
| SW-ENE-01 | EL FIRMWARE DEBE enviar telemetría de batería, voltaje y uso del canal cada T\_tel, y la temperatura interna en cada latido (D61). | V1 | D | Ver. | Propuesto |
| SW-UBI-02 | EL FIRMWARE DEBE enviar la presión barométrica para el cálculo de piso diferencial. | V2 | D | Inf. | Propuesto |
| SW-RIT-01 | EL FIRMWARE DEBE activar el respondedor UWB según SIS-RIT-01 y el receptor DEBE cumplir SIS-RIT-02 y 03. | V3 | E | Inf. | Propuesto |
| SW-INT-03 | CUANDO se asigne un wearable a un incidente, EL SISTEMA DEBE comprobar que tiene el node\_id y la clave pública del gateway, y avisar si faltan (D28). | V1 | D | Inf. | Propuesto |
| SW-INT-04 | AL ABRIR un incidente, EL NODO GATEWAY DEBE anunciar su node\_id y su clave pública en el canal privado (D27). | V1 | D | Inf. | Propuesto |
| SW-CON-05 | CUANDO el wearable acepte una cancelación (SIS-UI-06), EL FIRMWARE DEBE dejar de repetir el mayday y enviar la cancelación por el mismo camino que el mayday: mensaje directo con confirmación y difusión de respaldo (D28). | V1 | E | Inf. | Propuesto |

### 7.2 Ingesta y motor de estados (servidor local)

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| SW-DAT-01 | LA INGESTA DEBE leer los paquetes del nodo gateway por puerto serie y guardarlos en la tabla evento (Anexo B3) con los campos de SIS-DAT-03. | V1 | E | Inf. | Aprobado (plan) |
| SW-CON-03 | EL MOTOR DE ESTADOS DEBE calcular el estado de cada bombero (OK, sin reporte, inmóvil, mayday, alerta térmica, batería baja) a partir de los eventos y los parámetros de 4.1. | V1 | E | Inf. | Aprobado (plan) |
| SW-CON-04 | Retirado el 27-11-2026: Meshtastic entrega la confirmación al wearable de forma nativa en los mensajes directos (ver SW-CON-02). | V1 | E | Inf. | Retirado |
| SW-INT-02 | LA INGESTA DEBE cumplir SIS-INT-03 ante desconexiones del puerto serie. | V1 | E | Inf. | Propuesto |
| SW-DAT-02 | EL ESQUEMA DE DATOS DEBE versionarse y migrarse sin pérdida de registros. | V1 | I | Inf. | Propuesto |
| SW-UBI-03 | EL MOTOR DE ESTADOS DEBE estimar el piso con la diferencia de presión entre el wearable y una referencia en el puesto de mando. | V2 | E | Lim. | Propuesto |

### 7.3 Interfaz web local

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| SW-UI-01 | EL SERVIDOR LOCAL DEBE entregar los datos y recibir las acciones de la interfaz por la red WiFi local, sin internet ni red celular. LA INTERFAZ DEBE funcionar en el navegador de la laptop del servidor y en una app Android instalada a mano en la tablet, que trae la interfaz incluida y encuentra el servidor en la red local sin que nadie escriba una dirección (D40). | V1 | D | Inf. | Propuesto |
| SW-UI-02 | AL INICIAR, LA INTERFAZ DEBE pedir elegir un perfil (CI, ayudante general, operador de RF) sin contraseña. En V1 los perfiles tienen los mismos permisos. | V1 | D | — | Aprobado (autor) |
| SW-UI-03 | LA INTERFAZ DEBERÍA abrir en vista operativa para el CI y el ayudante, y en vista técnica (señal, uso del canal, batería de repetidores) para el operador de RF. | V1 | D | — | Implementado |
| SW-UI-04 | LA INTERFAZ DEBE mostrar un mapa con mapas descargados previamente de la jurisdicción y la zona de apoyo; fuera de cobertura, DEBE mostrar las posiciones sobre una grilla UTM con datum WGS-84 (D36). | V1 | D | Inf. | Propuesto |
| SW-UI-05 | EL MAPA DEBE mostrar bomberos con su estado, repetidores con batería y alimentación, y el puesto de mando. | V1 | D | Inf. | Propuesto |
| SW-UI-06 | LA INTERFAZ DEBE mostrar tarjetas agrupadas por cuadrilla, en el orden que fije el CI, con el líder primero (D57). | V1 | D | Inf. | Propuesto (ajustado 01-12, D57) |
| SW-ASG-01 | CUANDO un operador seleccione uno o más bomberos en el mapa o en la lista, LA INTERFAZ DEBE permitir agruparlos en una cuadrilla, designar un líder entre ellos y escribir la tarea como texto libre. | V1 | D | — | Aprobado (autor) |
| SW-ASG-02 | LA INTERFAZ NO DEBE exigir datos previamente registrados (tareas, unidades ni nombres) para completar una asignación; un nodo sin asignar se puede nombrar en el momento. | V1 | D | — | Aprobado (autor) |
| SW-ASG-03 | CUANDO un bombero pase a otra cuadrilla, EL SISTEMA DEBE cerrar su pertenencia anterior y conservar el historial. | V1 | D | — | Aprobado (autor) |
| SW-ASG-04 | EL SISTEMA DEBE registrar hora y perfil de cada cambio de cuadrilla, líder o tarea. | V1 | D | — | Aprobado (autor) |
| SW-DAT-03 | LA EXPORTACIÓN DEBE generar los registros SCI 211 (llegadas) y SCI 204 (asignaciones) en el formato oficial de Bomberos de Chile, más el registro completo y el registro de despliegues (cuadrilla, integrantes, salida, regreso y tiempo total de cada despliegue; D58) en formato abierto (CSV). | V1 | I | PV | Implementado (decisión 27-11; ajustado 01-12, D58; formato provisorio) |
| SW-DAT-04 | LA INTERFAZ DEBE permitir reproducir un incidente cerrado sobre el mapa. | V1 | D | Inf. | Implementado |
| SW-SEG-01 | LA INTERFAZ DEBE cumplir SIS-SEG-01 con un aviso permanente de modo sombra. | V1 | I | Inf. | Aprobado (plan) |
| SW-UI-07 | AL ABRIR un incidente nuevo, LA INTERFAZ DEBE mostrar la pantalla de enlace de wearables antes de dar acceso a la vista operativa; se enlazan solo los equipos que se activarán, sin exigir N\_bomberos (D32). | V1 | D | Inf. | Aprobado (decisión 30-11) |
| SW-UI-08 | CUANDO se recargue la interfaz con un incidente abierto, LA INTERFAZ DEBE volver directo a la vista operativa después de verificar la conexión con los nodos y traer las últimas actualizaciones, sin pasar de nuevo por el enlace (D32). | V1 | D | Inf. | Aprobado (decisión 30-11) |
| SW-UI-09 | CUANDO haya un mayday activo, LA INTERFAZ DEBE hacer parpadear su alarma a no más de 3 destellos por segundo (WCAG 2.3.1) y emitir un beep no invasivo, también en el primer mayday tras abrir la interfaz (D34). | V1 | D | Ver. | Aprobado (decisión 30-11) |
| SW-UI-10 | LA INTERFAZ DEBE ofrecer modos claro y oscuro de alto contraste y reservar el rojo de alarma para el mayday; el rojo institucional solo se usa en elementos de identidad (D34). | V1 | I | Inf. | Aprobado (decisión 30-11) |
| SW-UI-11 | LA INTERFAZ DEBE mostrar las condiciones actuales: el terreno, sobre el mapa topográfico descargado, y el clima de la estación meteorológica portátil del puesto de mando, con la hora de la lectura (D35). | V1 | D | PV | Implementado (decisión 30-11; terreno D85 y clima manual A15) |
| SW-ASG-05 | CUANDO aparezca en la vista operativa un nodo sin enlazar, LA INTERFAZ DEBE mostrarlo como "sin enlazar" y permitir enlazarlo ahí mismo, con nombre y una cuadrilla nueva, antes de que se despliegue; nadie sale solo (D32). El mínimo de integrantes por cuadrilla es N\_mín\_cuadrilla (D74). | V1 | D | PV | Aprobado (decisión 30-11; ajustado 01-12, D74) |
| SW-ASG-06 | CUANDO llegue un paquete de un nodo no registrado, EL SISTEMA DEBE guardarlo y mostrar el nodo y sus alertas como de un equipo no identificado, y LA INTERFAZ DEBE permitir identificarlo como un equipo registrado o uno nuevo, registrando hora y perfil (D47, D77). | V1 | D | Inf. | Aprobado (decisión 01-12, D77) |

Fuera de V1: dibujar polígonos de divisiones en el mapa (la división o unidad se escribe como texto), gateways secundarios de solo lectura, y las zonas de seguridad y rutas de escape (LCES) con el modo evacuación y su pase de lista (D33; opciones en claude/brainstorming.md). El diseño visual de la interfaz se trabaja aparte (documento de traspaso de UI).

## 8. Verificación

Cada requisito se verifica con uno de cuatro métodos y un criterio medible; las hipótesis de la tesis se demuestran con ensayos sobre los requisitos que las sostienen. Las tareas (T) conservan el número del plan; su descripción, su criterio de aceptación, su versión y su mes están en el catálogo del documento de hitos (hitos-v1-v2-v3.md).

### 8.1 Métodos

| Método | Qué es | Evidencia que deja |
| --- | --- | --- |
| I Inspección | Revisar documentos, configuración o el objeto físico | Lista de chequeo firmada, foto o archivo de configuración |
| A Análisis | Cálculo o modelo | Planilla o informe con supuestos (por ejemplo, Anexo C) |
| D Demostración | Mostrar que la función ocurre, sin medir cantidades | Registro del sistema o video |
| E Ensayo | Medir en condiciones controladas contra un criterio numérico | Datos crudos, análisis e intervalo de confianza |

### 8.2 Hipótesis y ensayos

| Hipótesis | Criterio | Requisitos | Ensayo | Lugar | Ver. |
| --- | --- | --- | --- | --- | --- |
| H1 | Entrega de posiciones forestales ≥ 95 % | SIS-RAD-02, SIS-UBI-01, SIS-RAD-03 | Mapa de cobertura (T2.1) y ejercicio con el GTO, hasta 20 nodos (T2.2) | Quebrada | V1 |
| UX | SUS ≥ 70; NASA-TLX reportado | SIS-UI-01, SIS-UI-02, SW-ASG-01 a 05 | Escenario simulado con 5 o más CI o capitanes (T6.2) | Cuartel | V1 |
| H2 | Retirada de la tesis (D38) | — | El ancla pasó a brainstorming | Cuartel, casa de humo | V2 |
| H4 | Piso correcto ≥ 90 % | SIS-UBI-05, SW-UBI-03 | Estimación en el cuartel de 3 pisos (T3.3) | Cuartel | V2 |
| H3 | Localización RIT más rápida con receptor (A/B) | SIS-RIT-02, SIS-RIT-04 | Equipos con y sin receptor, orden aleatorio (T4.3) | Casa de humo | V3 |

### 8.3 Ensayos de soporte

| Ensayo | Requisitos | Criterio |
| --- | --- | --- |
| Latencia de mayday de extremo a extremo | SIS-CON-02, SW-CON-02 | < 10 s en el 100 % de 50 activaciones |
| Motor de estados con eventos simulados | SIS-CON-01, 03, 07; SW-CON-03 | Todas las transiciones esperadas, prueba automatizada |
| Uso del canal real vs. calculado | SIS-RAD-03 | Uso medido < U\_canal con 20 nodos; error de predicción informado (T1.5) |
| Consumo y autonomía | SIS-ENE-01, SIS-ENE-02 | Consumo medido con medidor de energía; ≥ 12 h wearable, ≥ 4 h repetidor |
| Usabilidad del wearable con guantes | SIS-UI-03, SIS-UI-04, SIS-UI-06 | 5 bomberos lo usan sin instrucciones; T\_cancel y T\_bloqueo validados (T1.6) |
| Sellado | SIS-AMB-02 | Opera tras chorro de agua (T5.2) |
| Térmico en horno, luego casa de humo | SIS-AMB-05, SIS-SEG-03 | Transmite en Clase I y II; corte a U\_term (T5.3, T5.3b) |
| Declaración de EIRP | SIS-REG-01 | Potencia medida + ganancia − pérdidas ≤ 27 dBm por combinación |
| Modo sombra | SIS-SEG-01 | N incidentes sin interferencia operativa (T6.1), solo con carcasa resistente (D24, D25) |

## Anexo A. Fichas de plataforma y de modo

Una ficha dice cómo una plataforma concreta cumple cada capacidad del Anexo B1 y qué huecos tiene. Cambiar de plataforma es agregar una ficha; los requisitos no cambian.

### A.1 Plataforma V1: kit RAK WisBlock (Rev A)

Kit comprado como "900MHz None + Base Board n Mods 3" (tienda oficial RAK en AliExpress), \~$47.500 sin IVA. Barómetro y UWB se compran aparte. WisBlock solo admite baterías LiPo de 3,7–4,2 V.

| Capacidad | Componente | Ranura | Estado | Conf. |
| --- | --- | --- | --- | --- |
| CAP-RAD | RAK4631 (nRF52840 + SX1262), 22 dBm máx., antena 2 dBi | Núcleo | Cubierta | Ver. |
| CAP-GNSS | RAK12501 | A (UART) | Cubierta | Ver. |
| CAP-ACC | RAK1904 | B | Cubierta | Ver. |
| CAP-BARO (V2) | RAK1902 | C | Por comprar | Ver. |
| CAP-UWB (V3) | DWM3001CDK por cable (DW3110: 1 antena, sin PDoA); luego módulo IO propio | IO | Por comprar | Inf. |
| CAP-BLE (V2) | Radio BLE del nRF52840 | Núcleo | Cubierta | Ver. |
| CAP-TEMP | Sensor interno del nRF52840 o sensor dedicado | — | Hueco: elegir y validar | PV |
| CAP-BTN | Botón externo a un GPIO | IO | Hueco | PV |
| CAP-IND | LED de la placa base + vibrador o zumbador externo | IO | Hueco parcial | PV |
| CAP-MODO | Selector externo tapado a GPIO | IO | Hueco | PV |
| CAP-BAT | LiPo 3,7 V con medición por la placa base | Conector de batería | Por comprar | Ver. |
| CAP-USB | USB de la placa base | — | Cubierta | Ver. |

Verificar que las ranuras no entren en conflicto con el WisBlock IO Pin Mapper antes de comprar.

**Declaración de EIRP (SIS-REG-01)**

| Modo | Potencia | Antena | Pérdida de cable | EIRP | Cumple |
| --- | --- | --- | --- | --- | --- |
| Wearable | 22 dBm | 2 dBi | 0 dB | 24 dBm | Sí |
| Repetidor y gateway | 22 dBm | 5,8 dBi fibra | \~1 dB | \~26,8 dBm | Sí, sin margen: medir |

La potencia se declara con el valor medido, no con el configurado: la interfaz del RAK4631 permite configurar hasta +30 dBm, pero el transceptor se satura en 22 dBm (Hernández Ortiz et al., 2026).

### A.2 Plataforma Rev B: base propia con módulos WisBlock

Plataforma final de la tesis (D23). Es una placa base propia (KiCad) que recibe los mismos módulos WisBlock de la Rev A y suma la energía LiFePO4 y el UWB de la ficha A.3, para validarlos antes de integrar todo en una placa. Carcasa por escenario (D25): caja comercial IP67 en forestal; ULTEM 9085 + aislación en estructural.

| Capacidad | Componente | Estado | Conf. |
| --- | --- | --- | --- |
| CAP-RAD | Módulo RAK4631 (nRF52840 + SX1262), 22 dBm máx.; misma antena que A.1 | Propuesto | Ver. |
| CAP-GNSS | Módulo RAK12501 | Propuesto | Ver. |
| CAP-ACC | Módulo RAK1904 | Propuesto | Ver. |
| CAP-BARO (V2) | Módulo RAK1902; membrana de ventilación en la carcasa | Propuesto | Inf. |
| CAP-BLE (V2) | BLE del nRF52840 del RAK4631 | Propuesto | Ver. |
| CAP-UWB (V3) | DWM3001C en la base, por UART o SPI; solo TWR (D17) | Propuesto | Ver. |
| CAP-BAT | LiFePO4 3,6 V con BQ25170, buck-boost a 3,3 V y MAX17260 (como en A.3) | Hueco: buck-boost y driver del medidor | PV |
| CAP-TEMP | Sensor interno del MAX17260, junto a la batería | Propuesto | Inf. |
| CAP-BTN, CAP-IND, CAP-MODO | En la base propia; cierran los huecos de A.1 | Hueco | PV |
| CAP-USB | USB de la base propia hacia el nRF52840 | Propuesto | Ver. |

Aplican los criterios PCB-01, PCB-05, PCB-06, PCB-07 y PCB-08 de la ficha A.3. La declaración de EIRP es la de la ficha A.1, porque la radio y las antenas son las mismas. Los conectores de los módulos WisBlock en la base están por verificar con la documentación de RAK.

### A.3 Plataforma PCB propia (Rev C)

Aprobada por el autor el 28-11-2026 (D18). Usa módulos ya validados en RF: el diseño propio se limita a alimentación, sensores y las antenas de LoRa, BLE y GNSS, porque la antena UWB viene integrada en el DWM3001C. Batería LiFePO4 de 3,6 V (plan, tarea 5.1).

| Capacidad | Componente | Estado | Conf. |
| --- | --- | --- | --- |
| CAP-RAD | RAK4630-9 (nRF52840 + SX1262, 15 × 23 mm), hasta 22 dBm; antena LoRa por pad de 50 Ω o conector MHF | Propuesto | Ver. |
| CAP-BLE (V2) | BLE del nRF52840 del RAK4630; pad propio de 50 Ω y antena chip de 2,4 GHz | Propuesto | Ver. |
| CAP-GNSS | Quectel L76K (mismo chip del RAK12501); antena GNSS externa por u.FL, con vista al cielo | Propuesto | PV |
| CAP-ACC | ST LIS3DH (mismo chip del RAK1904) | Propuesto | Inf. |
| CAP-BARO (V2) | ST LPS22HB (mismo chip del RAK1902); la carcasa necesita membrana de ventilación | Propuesto | Inf. |
| CAP-UWB (V3) | DWM3001C (DW3110 + nRF52833 + antena integrada) como coprocesador por UART o SPI; solo TWR | Propuesto | Ver. |
| CAP-BAT | LiFePO4 3,6 V; cargador BQ25170 (VSET a 3,6 V, NTC en TS); buck-boost a 3,3 V; medidor MAX17260 | Hueco: buck-boost y driver del medidor | Ver. / PV |
| CAP-TEMP | Sensor interno del MAX17260 (±1 °C), junto a la batería | Propuesto | Inf. |
| CAP-BTN, CAP-IND, CAP-MODO | Iguales que en A.1 | Hueco | PV |
| CAP-USB | USB del nRF52840 | Propuesto | Ver. |

Criterios de diseño de esta plataforma (propuestos; no cuentan en el total del capítulo 4):

| ID | Criterio | Conf. |
| --- | --- | --- |
| PCB-01 | La potencia LoRa se mide en un punto de prueba de 50 Ω para declarar el EIRP con el valor medido (SIS-REG-01) | Ver. |
| PCB-02 | Cada radio tiene una línea de 50 Ω (coplanar con plano de tierra) y una red π de ajuste antes de su antena | Inf. |
| PCB-03 | Antenas en bordes opuestos: LoRa y UWB hacia afuera del cuerpo, GNSS hacia el cielo con el bombero de pie | Inf. |
| PCB-04 | La ganancia realizada de cada antena se mide sobre un torso o fantoma y se registra en el Anexo C | Inf. |
| PCB-05 | El MCU corta la alimentación del UWB (encendido solo con mayday) y del GNSS | Inf. |
| PCB-06 | El nivel de batería se mide por conteo de coulomb, porque la curva del LiFePO4 es plana | Ver. |
| PCB-07 | Componentes de −40 a +85 °C; la temperatura interna no pasa de 85 °C en la Clase II | Inf. |
| PCB-08 | La Rev B tiene puentes para medir la corriente de cada riel y SWD para ambos MCU | Inf. |

Revisiones (D18): Rev A, kit WisBlock con LiPo (ficha A.1); Rev B, base propia con los módulos WisBlock, la energía LiFePO4 de esta ficha y el DWM3001C; Rev C, esta ficha con todos los chips en una placa, con antenas ajustadas con VNA dentro de la carcasa y sobre el cuerpo. Pendiente: elegir el buck-boost de 3,3 V, y escribir el driver del MAX17260 o fijar la curva de LiFePO4 en la variante de firmware (PV).

### A.4 Fichas de modo

| Modo | Rol Meshtastic | Capacidades | Mensajes (B2) | Alimentación | Ver. |
| --- | --- | --- | --- | --- | --- |
| Wearable | TRACKER (plan, T1.1) | RAD, GNSS, ACC, TEMP, BTN, IND, BAT, MODO | Posición, latido, mayday, inmovilidad, térmica, telemetría | LiPo | V1 |
| Repetidor | ROUTER (REPEATER no aparece en la lista de nodos), con rebroadcast\_mode = ALL fijado en un segundo paso: al elegir ROUTER, la 2.7.26 lo deja en CORE\_PORTNUMS\_ONLY y no retransmite el puerto privado (corrección 01-12, Ver. en el código; PV en banco) | RAD, BAT, MODO, IND | Telemetría, latido con modo | 12 V del carro o batería | V1 |
| Gateway | CLIENT conectado por puerto serie (PV) | RAD, USB, MODO | Confirmación de mayday | USB del servidor local | V1 |
| Ancla (retirada a brainstorming, D38) | Por definir | — | — | Por definir | V2 |
| Receptor RIT | Por definir | RAD, UWB, pantalla, tono | Ninguno nuevo; escucha | Batería | V3 |

## Anexo B. Control de interfaces

Cuatro contratos separan las piezas del sistema. Mientras se respeten, se puede cambiar el hardware, el firmware o la interfaz sin tocar el resto.

### B1. Capacidades

| ID | Capacidad | Mínimo exigido | Modos | Ver. |
| --- | --- | --- | --- | --- |
| CAP-RAD | Radio LoRa | 915–928 MHz, presets Meshtastic, potencia configurable | Todos | V1 |
| CAP-GNSS | Posición satelital | Fix exterior con hora | Wearable | V1 |
| CAP-ACC | Acelerómetro | Detectar inmovilidad durante T\_inmóvil | Wearable | V1 |
| CAP-TEMP | Temperatura interna | Resolución ≤ 1 °C hasta al menos 80 °C | Wearable | V1 |
| CAP-BTN | Botón | Pulsación sostenida con guantes | Wearable | V1 |
| CAP-IND | Indicadores | Luz + vibración o tono | Wearable, repetidor | V1 |
| CAP-BAT | Batería | Recargable, nivel medible | Todos salvo gateway | V1 |
| CAP-MODO | Selector de modo | Físico, tapado, 2 posiciones: nodo e infraestructura (D37) | Todos | V1 |
| CAP-USB | Conexión de datos | Serie por USB | Gateway; todos para configurar | V1 |
| CAP-BARO | Barómetro | Resolución suficiente para distinguir pisos (por validar en T3.3) | Wearable; gateway como referencia de piso | V2 |
| CAP-BLE | Bluetooth de baja energía | Escaneo y anuncio | Wearable (sin uso asignado desde D38) | V2 |
| CAP-UWB | Banda ultra ancha | TWR con 1 antena en el wearable; TWR + PDoA con 2 antenas en el receptor | Wearable, receptor | V3 |

### B2. Mensajes por radio

Se usan los paquetes estándar de Meshtastic cuando alcanzan, y un puerto privado para los eventos propios. Supuesto de tamaño: \~50 bytes por paquete de posición.

| Mensaje | Transporte | Campos mínimos | Cuándo | Origen | Ver. |
| --- | --- | --- | --- | --- | --- |
| Posición | POSITION\_APP (estándar) | lat, lon, alt, hora del fix | Según SIS-UBI-01 | Wearable | V1 |
| Telemetría | TELEMETRY\_APP, DeviceMetrics (estándar) | batería, voltaje, uso del canal, tiempo en aire (la temperatura interna va en el latido, D61) | Cada T\_tel | Todos | V1 |
| Latido | Puerto privado | modo, estado local (un "inmóvil" inicia la inmovilidad como respaldo, D55), contador, clave del gateway, mayday activo (id) si lo hay (D51), temperatura interna (D61) | Cada T\_latido | Todos | V1 |
| Mayday | Puerto privado, mensaje directo al gateway con want\_ack (sin want\_response), más difusión de respaldo en el canal privado (D28) | id (entero aleatorio de 32 bits por activación, el mismo en todas las copias, D50), hora, última posición conocida con la hora de su fix, número de envío (D62) | Al activar; Meshtastic hace 3 envíos (el original y 2 reintentos; el último por inundación) y luego el firmware repite cada T\_latido | Wearable | V1 |
| Confirmación de mayday | ACK nativo de Meshtastic (automático, de extremo a extremo) | id del mayday | Al recibirlo | Gateway | V1 |
| Inmovilidad | Puerto privado | segundos sin movimiento y hora de inicio (D62) | Al cumplirse T\_inmóvil | Wearable | V1 |
| Alerta térmica | Puerto privado | temperatura | Al superar U\_term | Wearable | V1 |
| Acceso | Retirado (D38): el registro de entrada y salida es manual en la tablet | wearable, ancla, sentido, hora | Al cruzar | — | V2 |
| Presión | TELEMETRY\_APP, ambiente (estándar) | presión | Cada T\_tel o al cambiar | Wearable; gateway como referencia | V2 |
| Cancelación de mayday | Puerto privado, mismo camino que el mayday (D28) | id del mayday (el de la activación que cancela, D50), hora, última posición conocida (D51) | Al aceptar T\_cancel (SIS-UI-06) | Wearable | V1 |

Puerto privado: 300 (D60). Los mensajes del puerto privado se definen en proto/lorabeacon.proto (formato 1, D62), con versión del formato y hora de envío, donde 0 = sin hora válida (D51). Correcciones del 01-12, verificadas en el firmware 2.7.26: DeviceMetrics no trae temperatura, que ahora va en el latido (D61); el originador de un mensaje con want\_ack hace 3 envíos, no 5 (NUM\_RELIABLE\_RETX = 3). Tiempo en aire con MediumFast (fórmula de Semtech; SF9, 250 kHz, CR 4/5, preámbulo de 16 símbolos; encabezado de 16 bytes, 7 bytes de Data y 12 más con cifrado PKI): mayday de 57 bytes en la difusión 0,19 s y de 69 bytes en el mensaje directo 0,22 s; confirmación de \~27 bytes 0,13 s; latido de 40–49 bytes 0,16–0,18 s; ida y vuelta del mayday directo 0,35 s con 1 salto y 1,05 s con 3 saltos (cálculo propio, sin esperas de contención). Antes decía mayday de \~40 bytes 0,16 s, confirmación de \~20 bytes 0,11 s e ida y vuelta de 0,27 s y 0,81 s.

### B3. Modelo de datos

Las siete tablas del plan, tres para cuadrillas y tareas, el historial de node\_id (D27), la bitácora de acciones (D41) y los despliegues de cuadrilla (D56). Evento y alarma guardan el node\_id de origen tal como llegó, para no perder los paquetes de un nodo no identificado (D47). Desde D27 la identidad de cada equipo es su id propio; el node\_id de Meshtastic es un dato que cambia. Las horas se guardan en la hora local del servidor; las posiciones, en latitud y longitud (D36: UTM solo al mostrar y exportar).

| Tabla | Campos | Origen |
| --- | --- | --- |
| bombero | id PK, nombre, rol, activo | Plan |
| dispositivo | id PK (etiqueta impresa en la carcasa), node\_id actual, tipo (wearable, rit, repetidor, gateway), hw\_version | Plan (+ gateway) |
| nodo\_historial | dispositivo\_id, node\_id, desde, hasta | D27 |
| incidente | id PK, nombre, tipo (forestal, estructural, entrenamiento), inicio, fin, modo\_sombra, t\_zona\_min, t\_rastro | Plan (+ nombre, T\_zona y T\_rastro, D41) |
| asignacion | incidente\_id, bombero\_id, dispositivo\_id, desde, hasta; a lo más una asignación abierta (sin hasta) por dispositivo en cada incidente | Plan (restricción ajustada, D41) |
| evento | id PK, incidente\_id (vacío si no hay incidente abierto), node\_id (origen), dispositivo\_id (vacío si el node\_id no estaba registrado; se completa una sola vez al identificarlo, D47), tipo (pos, latido, mayday, cancelacion, inmovil, termica, telemetria), ts\_rx, ts\_tx, lat, lon, alt\_m, presion\_hpa, temp\_c, bat\_pct, rssi, snr, hops, extra JSON (en telemetría: channel\_utilization y air\_util\_tx) | Plan (+ claves y tipos según B2, D41; + node\_id, D47) |
| acceso | bombero\_id, acceso (texto), sentido (entrada, salida), ts, perfil (registro manual en la tablet, D38) | Plan (V2) |
| alarma | id PK, incidente\_id (vacío si llegó sin incidente abierto, D48), node\_id (origen), mayday\_id (D50; único junto con node\_id), dispositivo\_id (vacío hasta identificar el nodo, D47), tipo, ts\_inicio, ts\_ack, ack\_por (perfil), ts\_cancelacion, cancelado\_por (node\_id del equipo que canceló), ts\_cierre, cierre\_por (perfil), confirmado\_por (radiofrecuencia, visual, compañero u otro), confirmado\_texto (D31) | Plan (+ perfil; + claves, D41; + node\_id y mayday\_id, D47, D48 y D50) |
| cuadrilla | id PK, incidente\_id, nombre, lider\_bombero\_id, unidad\_sci (texto), creada, disuelta, orden (posición que fija el CI, D57) | Nueva (+ orden, D57) |
| despliegue | id PK, cuadrilla\_id, desde, perfil\_desde, hasta, perfil\_hasta (cada despliegue de una cuadrilla, hasta su repliegue; D56). Cada fila es un despliegue: el tiempo parte de cero en el siguiente y las anteriores quedan como registro. Los integrantes de cada despliegue salen de miembro\_cuadrilla (los que fueron miembros en algún momento entre desde y hasta, con sus propias horas) y el tiempo total es hasta − desde (D58) | Nueva (D56, D58) |
| miembro\_cuadrilla | cuadrilla\_id, bombero\_id, desde, hasta | Nueva |
| tarea | cuadrilla\_id, texto, desde, perfil | Nueva |
| bitacora | id PK, incidente\_id, ts, perfil, tipo, detalle | Nueva (D41) |

### B4. Interfaz entre el servidor local y la interfaz web

Implementación (D39): REST para las acciones y SSE para el flujo de eventos, con un número de secuencia que permite retomar tras una reconexión (SW-UI-08). Rutas en el plan del prototipo (plan-prototipo-ci.md), sección 7.

| Operación | Función |
| --- | --- |
| Estado actual | Foto del incidente: bomberos, estados, posiciones, cuadrillas, nodos |
| Flujo de eventos | Actualizaciones en vivo hacia la interfaz (sin recargar) |
| Cuadrillas | Crear, cambiar miembros, líder y tarea; desplegar y replegar (D56); ordenar (D57); disolver (D84). Al cerrar el incidente con cuadrillas desplegadas, o al disolver una desplegada, avisar y replegarlas solo con confirmación (D59) |
| Nodos no identificados | Identificar como un equipo registrado o uno nuevo (D47, D77); marcar o desmarcar como ajeno (D77, D83) |
| Enlaces | Enlazar un equipo con un bombero; desenlazar con motivo, aviso y confirmación, nunca con un mayday sin cerrar; cambiar de equipo conservando al bombero (D63) |
| Reconocer alarma | Registra hora y perfil |
| Exportar | SCI 211, SCI 204, registro completo y registro de despliegues (D58) en CSV |
| Mapas offline | Zonas con mapa y sus archivos PMTiles (mapa base, relieve y, opcional, imagen satelital), leídos por partes (peticiones Range) desde el servidor local (D39, D85, D87) |
| Recorridos | Posiciones de cada bombero durante T\_rastro, atribuidas a quien tenía el equipo a esa hora (SIS-UBI-03, D63) |

## Anexo C. Presupuesto de enlace y de canal

MediumFast deja unos 40 dB de margen a 1 km en espacio libre y usa 6–18 % del canal con 20 bomberos; LongSlow satura el canal y se descarta.

### C.1 Canal

Tiempo en aire con la fórmula de Semtech para un paquete de \~50 bytes (supuesto), preámbulo de 16 símbolos. Uso del canal = 20 bomberos × 1 paquete cada 60 s, sin telemetría ni colisiones: la realidad es peor.

| Preset | SF / ancho de banda | Tiempo en aire | Uso, 1 salto | Uso, 3 saltos | Decisión |
| --- | --- | --- | --- | --- | --- |
| ShortFast | SF7 / 250 kHz | 0,053 s | 1,8 % | 5,3 % | Alternativa; se compara en T2.1 (D19) |
| MediumFast | SF9 / 250 kHz | 0,181 s | 6,0 % | 18,1 % | Preset inicial (D2) |
| LongFast | SF11 / 250 kHz | 0,641 s | 21,4 % | 64,1 % | Descartado: satura con 20 nodos |
| LongSlow | SF12 / 125 kHz | 3,547 s | 118 % | 355 % | Descartado: excede el canal |

### C.2 Enlace

Pérdida en espacio libre a 915 MHz: 77,7 dB a 200 m, 91,7 dB a 1 km y 101,2 dB a 3 km (cálculo propio). Atenuación tolerada medida en laboratorio con cable y atenuadores (Hernández Ortiz et al., 2026): ShortFast 110–120 dB, MediumFast 135–150 dB, LongFast \~155 dB.

| Concepto | Valor (MediumFast, 1 km) | Conf. |
| --- | --- | --- |
| Atenuación tolerada (cota baja) | 135 dB | Lim. |
| Espacio libre | −91,7 dB | Ver. |
| Margen de desvanecimiento M\_desv | −5 dB | Lim. |
| Disponible para cuerpo, vegetación y relieve | \~38 dB | Inf. |

Las ganancias de antena (+2 dBi wearable, +5,8 dBi repetidor) suman a favor. En interiores (V2) se restan además 10–15 dB por concreto y \~10 dB por losa (evidencia limitada). El ensayo T2.1 reemplaza estos supuestos por datos de terreno.

## Anexo D. Matriz de trazabilidad

Toda necesidad tiene al menos un requisito y un método de verificación; ninguna queda huérfana.

| Necesidad | Requisitos del sistema | Hardware y software | Hipótesis | Ver. |
| --- | --- | --- | --- | --- |
| NEC-01 Quién está y desde cuándo | SIS-CON-01, 05; SIS-RAD-03; SIS-UI-01; SIS-INT-03, 04 | SW-CON-03, SW-UI-06 | — | V1 |
| NEC-02 Mayday e inmovilidad | SIS-CON-02, 03, 10, 11; SIS-UI-04, 06 | HW-CON-01, HW-UI-01; SW-CON-01, 02, 05; SW-INT-03, 04; SW-UI-09 | — | V1 |
| NEC-03 Ubicación en mapa | SIS-UBI-01, 02, 03, 07; SIS-RAD-02, 04 | HW-UBI-01; SW-UBI-01; SW-UI-04, 05, 11 | H1 | V1 |
| NEC-04 Cuadrillas sin bloqueo | — | SW-ASG-01 a 06 | UX | V1 |
| NEC-05 Registro SCI 211 y 204 | SIS-CON-04; SIS-DAT-02 | SW-DAT-03 | — | V1 |
| NEC-06 Interfaz intuitiva | SIS-UI-01, 02 | SW-UI-01, 02, 03, 07, 08, 10 | UX | V1 |
| NEC-07 Estado de repetidores | SIS-CON-07, 08; SIS-ENE-02, 03 | HW-RAD-02 a 04; HW-ENE-03; HW-AMB-02; SW-ENE-01 | — | V1 |
| NEC-08 Portar sin cambiar el EPP | SIS-UI-03, 04, 05; SIS-INT-02; SIS-AMB-03; SIS-ENE-01; SIS-SEG-02 | HW-UI-02; HW-ENE-02; HW-SEG-02 | — | V1 |
| NEC-09 Sin riesgo agregado | SIS-CON-06; SIS-SEG-01, 03, 04; SIS-AMB-01, 02, 04, 05 | HW-SEG-01; HW-AMB-01; SW-SEG-01 | — | V1, V2 |
| NEC-10 Sin internet | SIS-INT-01, 04 | SW-UI-01 | — | V1 |
| NEC-11 Datos personales | SIS-RAD-01; SIS-DAT-01, 04; SIS-REG-03 | SW-DAT-02 | — | V1 |
| NEC-12 Norma de espectro | SIS-REG-01, 02 | SW-RAD-02; Anexo A.1 | — | V1, V3 |
| NEC-13 Entradas y salidas | SIS-UBI-06, 08 | — | H2 | V2 |
| NEC-14 Piso | SIS-UBI-05, 06 | HW-UBI-02; SW-UBI-02, 03 | H4 | V2 |
| NEC-15 Búsqueda RIT | SIS-RIT-01 a 04 | HW-RIT-01, 02; SW-RIT-01 | H3 | V3 |
| NEC-16 Medir hipótesis | SIS-CON-09, 10, 11; SIS-DAT-03 | SW-DAT-01 | H1–H4 | V1–V3 |

Requisitos de mantenimiento sin necesidad directa (SIS-MNT-01 a 03, SW-RAD-01, SW-INT-01, 02) trazan al principio rector de independencia de plataforma.

## Anexo E. Equivalencias R1–R16 del plan

Los 16 requisitos del plan se conservan; ocho tienen ajustes, aprobados por el autor el 27-11-2026 y, el de R1, el 30-11-2026.

| Plan | Nuevo ID | Cambio |
| --- | --- | --- |
| R1 | SIS-CON-01 | Tolerancia K\_latido × T\_latido + T\_gracia antes de marcar SIN REPORTE, y antigüedad del último contacto visible (D42) |
| R2 | SIS-CON-02 | Agrega la cuadrilla a la alarma; "presione el botón" pasa a "active el mayday" (ver SIS-UI-04) |
| R3 | SIS-CON-03 | T\_inmóvil ajustado por el autor a 150 s (antes 30 s) |
| R4 | SIS-UBI-04 | Incorpora el criterio ≥ 99 % de H2; retirado el 30-11 (D38) |
| R5 | SIS-UBI-01 | D\_mov ajustado por el autor a 12 m (antes 30 m) |
| R6 | SIS-RIT-01 | Ninguno |
| R7 | SIS-RIT-02 | Ninguno |
| R8 | SIS-CON-06 | Umbral como parámetro U\_term |
| R9 | SIS-CON-07 | Agrega aviso recomendado durante el incidente |
| R10 | SIS-INT-01 | Ninguno |
| R11 | SIS-RAD-01 | Ninguno |
| R12 | SIS-DAT-01 | Ninguno; la exportación SCI va en SIS-DAT-02 |
| R13 | SIS-UI-01 | Ninguno |
| R14 | SIS-INT-02 | Ninguno |
| R15 | SIS-UI-03 | Ninguno |
| R16 | SIS-UI-05 | La asignación es con código; la opción del ancla se retiró (D38) |

## Anexo F. Registro de decisiones

Ocho decisiones vienen del plan (una cambia), ocho son del 27-11-2026, dos del 28-11-2026, doce del 29-11-2026, dieciséis del 30-11-2026 y treinta y cuatro del 01-12-2026. Cambiar una decisión exige una fila nueva, no editar la anterior.

| ID | Decisión | Alternativa descartada | Motivo | Estado |
| --- | --- | --- | --- | --- |
| D1 | Meshtastic sobre LoRa 915–928 MHz, región ANZ, ≤ 27 dBm EIRP | LoRaWAN con gateway; MeshCore | Sin infraestructura, malla en quebradas, hardware barato | Vigente |
| D2 | MediumFast al inicio; ShortFast con repetidores; intervalo adaptativo | LongFast y LongSlow | Capacidad del canal con 20 nodos (Anexo C) | Vigente, ampliada 27-11 |
| D3 | Kit WisBlock desde el inicio, sin T1000-E; PCB propia después | T1000-E comercial en Fases 1–2 | Costo del T1000-E; mismos chips que la PCB final | Cambiada 27-11 |
| D4 | RIT con UWB: distancia TWR + ángulo PDoA, activado por mayday | Bluetooth Channel Sounding; intensidad RSSI | Mejor puntaje en la matriz del plan | Vigente, V3 |
| D5 | Contabilidad estructural con ancla de acceso | Registro manual en tablet | Automatiza la contabilidad del SCI | Reemplazada por D38 (30-11) |
| D6 | Python + SQLite + interfaz web local; ATAK opcional | Solo ATAK; nube | Dominio del lenguaje, sin internet, UX propia | Vigente; precisada por D39 (30-11) |
| D7 | Montaje en pechera o arnés del ERA sin modificar EPP; ULTEM 9085 + aislación | Casco (MSA lo prohíbe); PEEK | Protección bajo el traje | Vigente; montaje forestal por definir con el GTO (opción: mochila de hidratación) |
| D8 | Horno como ensayo térmico principal; casa de humo como validación | Solo casa de humo | Repetible antes del fuego real | Vigente |
| D9 | Alcance por versiones: V1 forestal prioritaria; V2 y V3 dentro de la tesis en etapas finales | Desarrollo paralelo de las tres capas | Foco para una persona; H2–H4 se mantienen | Vigente 27-11 |
| D10 | Un nodo base con modos y selector físico tapado y marcado | Hardware distinto por función | Menos diseños y repuestos | Vigente 27-11; precisada por D37 (30-11) |
| D11 | Repetidor de campo: operador de RF, carro o trípode, ≥ 4 h, misma potencia, antena de mayor ganancia y altura | Más potencia de transmisión | El enlace de subida limita; norma de EIRP | Vigente 27-11 |
| D12 | Complementar el SCI con contabilidad y exportación SCI 211 y 204 | Aplicación integral del SCI | Alcance, hipótesis medibles, adopción por la institución | Vigente 27-11 |
| D13 | Cuadrillas con líder y tarea en texto libre | Catálogo de tareas | No bloquear la operación | Vigente 27-11 |
| D14 | Perfiles sin inicio de sesión | Cuentas con contraseña | Equipo local sin internet; rapidez | Vigente 27-11 |
| D15 | Requisitos independientes de la plataforma, con fichas y contratos | Requisitos por hardware | Cambiar de plataforma sin rehacer el enfoque | Vigente 27-11 |
| D16 | Un solo documento según ISO/IEC/IEEE 29148 con anexos | Varios documentos; documento por capas | Una fuente de verdad mantenible por una persona | Vigente 27-11 |
| D17 | UWB: el wearable solo responde TWR con 1 antena; el ángulo (PDoA) lo mide el receptor RIT con 2 antenas | PDoA en el wearable y en el ancla | El DW3110 y el DWM3001C no tienen PDoA; modelo AirTag; el presupuesto ya separaba los kits | Vigente 28-11; precisa D4 |
| D18 | Tres revisiones: A, kit WisBlock con LiPo; B, base propia con módulos WisBlock, energía LiFePO4 y DWM3001C; C, PCB con los mismos chips (RAK4630, LIS3DH, LPS22HB, L76K) y DWM3001C | Chips sueltos (nRF52840 + SX1262 + DW3110); GNSS SAM-M10Q; PCB completa sin etapa intermedia | Mismos chips que V1 (resultados comparables, variante rak4631); sin diseño RF a 6,5–8 GHz; energía validada antes de integrar todo | Aprobada por el autor 28-11 |
| D19 | MediumFast es el preset de V1 en todos los escenarios, con o sin repetidores; ShortFast queda como alternativa que se compara en T2.1 | Cambiar a ShortFast cuando haya repetidores | Un solo preset evita coordinar el cambio en todos los nodos durante el incidente; el canal queda en 6–18 % (Anexo C) | Aprobada por el autor 29-11; precisa D2 |
| D20 | El sellado (SIS-AMB-02) y el corte de carga por temperatura (SIS-SEG-03) pasan a V2, junto con sus ensayos T5.2 y T5.3b | Ensayo básico en F1; terreno V1 con restricción | Sus ensayos están en F6 (meses 8–10), después de H1 y del modo sombra forestal | Aprobada por el autor 29-11 |
| D21 | Firmware base: Meshtastic 2.7.26 (beta) para T1.1; se evalúa pasar a 2.8 cuando haya una beta, antes de G1. El node\_id no se usa como identidad fija del bombero (Anexo B3) | 2.8.1 alpha desde el inicio | 2.8.1 es alpha y Meshtastic recomienda esperar; 2.8 cambia el número de nodo y trae entrega verificada de mensajes directos | Aprobada por el autor 29-11 |
| D22 | H1 y la prueba de canal con 6 wearables reales más nodos de carga que simulan el tráfico de N\_bomberos; la entrega se mide en los reales | Comprar kits hasta 20 nodos; préstamo | No aumenta el déficit (\~910.000 CLP más con 14 kits) | Aprobada por el autor 29-11 |
| D23 | La Rev C (PCB propia, ficha A.3) pasa a trabajo futuro; la tesis cierra con la Rev B, y V2 y V3 se ensayan con WisBlock extendido o con la Rev B | Rev C como entregable; solo diseño en KiCad | Carga de los meses 8–10 para una persona; saldo del presupuesto pasa a positivo | Aprobada por el autor 29-11; precisa D18 |
| D24 | El modo sombra en incidentes reales (T6.1) solo se hace con una carcasa resistente, cualquiera sea la revisión (A, B o C) | Modo sombra con la Rev A en los meses 4–5; restringirlo a quienes no están en la línea de fuego | Batería y carcasa sin ensayar cerca del fuego; lo revisará el comité de ética (G0) | Aprobada por el autor 29-11; precisa D20 |
| D25 | Carcasa resistente por escenario: en forestal, sellado (SIS-AMB-02), Clase I y corte térmico (SIS-SEG-03), con caja comercial IP67 de policarbonato o nylon; en estructural, además Clase II, con ULTEM 9085 por servicio externo | ULTEM para todo; PETG o ASA con aislación | El PETG y el ASA se ablandan cerca de 80–100 °C; la Clase II viene de ensayos de bomberos estructurales | Aprobada por el autor 29-11; precisa D7 |
| D26 | 4 nodos de carga (kit básico sin GNSS) con fondos de la Etapa 3; si llegan tarde, la carga se inyecta desde los repetidores | Solo carga desde los repetidores; 2 nodos más repetidores | La carga repartida en el terreno reproduce mejor las colisiones; \~$153.000 con IVA y envío | Aprobada por el autor 29-11; precisa D22 |
| D27 | Cada equipo se identifica por un id propio (etiqueta impresa) como clave; el node\_id se guarda con su historial; el gateway anuncia su node\_id y su clave pública al abrir el incidente | Fijar la versión 2.7; clave pública como identidad | En la 2.8 el número de nodo se deriva de la clave pública y cambia al actualizar | Aprobada por el autor 29-11; precisa D21 |
| D28 | Mayday por mensaje directo con confirmación de extremo a extremo (ya existe en la 2.7) más difusión de respaldo en el canal privado; al asignar se comprueba la clave del gateway. Corrige la justificación de D21: la 2.8 agrega verificación criptográfica, no la confirmación | Sin respaldo; solo difusión | Los mensajes directos necesitan la clave pública del destinatario; el mayday no puede depender de un solo camino | Aprobada por el autor 29-11 |
| D29 | En V1 el repetidor va protegido (dentro del carro o bajo techo, con la antena afuera) y en trípode solo con buen tiempo; su sellado llega con V2 | Requisito de sellado propio en V1; todo a V2 sin restricción | Sin costo y coherente con D20 | Aprobada por el autor 29-11; precisa D20 |
| D30 | La UX de la interfaz del CI se diseña y prototipa en Figma (flujos en FigJam), en la cuenta del autor, siguiendo el plan de desarrollo UX U0–U6 de claude/handoff-ui.md | Tipo Design de Claude; mantener diseño en ambas herramientas | Estándar reconocible por el comité y la comandancia y paso directo a código; una sola fuente evita duplicar trabajo | Aprobada por el autor 29-11 |
| D31 | Cierre del mayday. El bombero lo cancela con una nueva pulsación de 5 s, aceptada solo pasados 5 s desde la activación; queda marcado como "cancelado por bombero" y, aun así, se cierra en la tablet con el mismo flujo de abajo. El bombero puede cancelar también después de que el mayday fue reconocido. Desde la tablet lo cierra cualquier perfil con el botón "Emergencia superada", tras elegir de forma obligatoria "Confirmado por": radiofrecuencia, visual, por compañero u otro (con texto). | Cancelar manteniendo apretado de forma continua; cierre solo por el CI; cancelación sin registro | Evita cancelar sin querer al seguir apretando. En forestal un mayday puede obligar a escapar a pie o en vehículo, así que el cierre exige una confirmación explícita; la disciplina de quien opera la tablet reemplaza los permisos (SW-UI-02) | Aprobada por el autor 30-11; tiempos por validar en T1.6 |
| D32 | Enlace previo obligatorio. La pantalla de enlace de wearables va antes de la vista operativa; se enlazan solo los equipos que se activarán. Un bombero que llega después se enlaza y sale en una cuadrilla nueva, nunca solo. Al recargar, la interfaz vuelve a la vista operativa tras verificar la conexión con los nodos y las últimas actualizaciones. | Operar sin enlace previo; exigir los N\_bomberos enlazados | Cada nodo visible tiene dueño y la clave del gateway (SW-INT-03) sin bloquear despliegues parciales | Aprobada por el autor 30-11 |
| D33 | Zonas de seguridad y rutas de escape (LCES) fuera del alcance de V1; las opciones evaluadas y el modo evacuación quedan en claude/brainstorming.md | Marcado manual por radio; marcado desde el wearable del líder; zonas precargadas por el CI | Las define cada cuadrilla en terreno y cambian continuamente; V1 prioriza la contabilidad | Aprobada por el autor 30-11 |
| D34 | Dirección visual de la interfaz: modos claro y oscuro de alto contraste; rojo institucional solo en elementos de identidad, separado del rojo de alarma; el mayday parpadea (como máximo 3 destellos por segundo, WCAG 2.3.1) y suena un beep no invasivo; lienzo de diseño de 1280 × 800 px en horizontal, revisado en 1180 × 820. | Rojo como acento general; una sola paleta | Un rojo reservado mantiene la urgencia del mayday; el alto contraste sirve al sol y de noche | Aprobada por el autor 30-11; la estética se ajusta tras el primer prototipo |
| D35 | El clima de "condiciones actuales" sale de la estación meteorológica portátil del puesto de mando; modelo y conexión por validar con el GTO (claude/informacion-por-validar.md) | Sin fuente de clima | El equipo ya existe; si se conecta a la laptop, el dato entra sin digitar | Aprobada por el autor 30-11 |
| D36 | Las coordenadas se muestran y exportan en UTM con datum WGS-84, según el estándar operativo nacional; la zona UTM y los dígitos se validan con el GTO | Latitud y longitud en grados | Es el formato que se dicta por radio en la operación; el registro interno puede seguir en latitud y longitud y convertirse al mostrar y exportar | Aprobada por el autor 30-11 |
| D37 | Selector físico de 2 posiciones: nodo (wearable) e infraestructura. En infraestructura el equipo actúa como gateway mientras tenga conexión USB de datos con el servidor local, y como repetidor si no la tiene | Selector de 3 posiciones: wearable, repetidor y gateway (D10) | Menos posiciones que confundir en terreno; el rol de infraestructura se deduce de la conexión. Cuidado: la sola alimentación por USB, por ejemplo en el carro, no debe activar el modo gateway (inferencia) | Aprobada por el autor 30-11; precisa D10 |
| D38 | El ancla de acceso pasa a brainstorming por baja factibilidad física. H2 sale de la tesis; NEC-13 se cubre en V2 con un registro manual de entrada y salida en la tablet, del que sale la "última entrada" del mayday | Mantener el ancla en V2; dejar NEC-13 sin cubrir; reformular H2 con otra técnica | El autor considera el concepto física y técnicamente falible; el registro manual replica la contabilidad estructural del SCI sin hardware nuevo | Aprobada por el autor 30-11; reemplaza D5 |
| D39 | Stack del servidor local y la interfaz web. Servidor: FastAPI + uvicorn, SQLite con aiosqlite sin ORM, migraciones SQL numeradas con PRAGMA user\_version y conversión UTM con la librería utm. Interfaz: Svelte 5 + Vite + TypeScript + Tailwind v4 empaquetado, Inter local, MapLibre GL JS + PMTiles con grilla UTM propia (proj4). Tiempo real: SSE hacia la interfaz y REST para las acciones. Nada se pide fuera de la red local. | Flask; SQLAlchemy + Alembic; React + Vite; Leaflet con teselas raster; WebSocket | Lee el puerto serie y sirve eventos a la vez (SW-INT-02); dependencias mínimas para 10 tablas (SW-DAT-02); la maqueta preferida pasa casi 1:1 a componentes que escapan el texto libre (SW-ASG-02); las teselas vectoriales se recolorean en modo claro y oscuro (D34); EventSource se reconecta solo y retoma con Last-Event-ID (SW-UI-08) | Aprobada por el autor 30-11; precisa D6 |
| D40 | Clientes de la interfaz sin certificados ni dominio. La laptop abre la interfaz en su navegador por localhost, que el navegador trata como contexto seguro. La tablet usa una app Android (Capacitor) con la misma interfaz de D39 incluida, instalada a mano. La app encuentra el servidor por mDNS en la red local, con un código QR que muestra la laptop como respaldo y la dirección escrita como último recurso. Pantalla encendida y audio sin toque previo por funciones nativas de la app. La API publica su versión y la app avisa si no es compatible. | Navegador de la tablet por HTTP sin service worker; HTTPS con CA local instalada en cada tablet; dominio propio con certificado público y DNS local | Funciona sin internet ni en operación ni en mantenimiento (un certificado público exige renovarlo con internet cada \~60 días). No requiere controlar las IP ni los certificados de las tablets. La app trae la interfaz, así que muestra el estado sin conexión si cae el servidor | Aprobada por el autor 30-11; precisa D39 y SW-UI-01 |
| D41 | Anexo B3 completo para el prototipo. Evento y alarma llevan id, incidente y dispositivo. Incidente lleva nombre, T\_zona y T\_rastro. Los tipos de evento siguen B2: entra la cancelación de mayday (D31), la telemetría reemplaza a batería y guarda el uso del canal, y sale el acceso (D38). La asignación permite cambiar el wearable de bombero dentro del incidente, con una sola asignación abierta por dispositivo. Se agregan nodo\_historial (D27) y la bitácora de acciones con hora y perfil. El clima manual y las posiciones del PM y de la infraestructura llegan con una migración posterior. | Mantener B3 como estaba y resolver los vacíos en el código; UNIQUE(incidente\_id, dispositivo\_id) | Sin incidente ni dispositivo en evento y alarma no se sabe quién envió qué; la restricción anterior impedía reasignar un wearable con historial (SW-ASG-03); la API (B4) abre incidentes con nombre y T\_zona; la bitácora cumple SIS-CON-09 y SW-ASG-04 | Aprobada por el autor 30-11; precisa B3 |
| D42 | Un wearable pasa a SIN REPORTE tras K\_latido × T\_latido + T\_gracia sin enviar estado: 2 × 60 s + 15 s = 135 s con los valores iniciales. La antigüedad del último contacto se ve en cada fila desde el primer segundo. | Marcarlo apenas pasa T\_latido (60 s); tolerar 3 latidos (195 s) | Con el umbral en T\_latido, cualquier retraso de aire o de reintento hace oscilar el estado entre OK y SIN REPORTE. Dos latidos más un margen absorben una pérdida aislada sin esconder un corte real. Los valores se validan con la pérdida medida en T1.5 y T2.1 | Aprobada por el autor 30-11; precisa SIS-CON-01 |
| D43 | Cuando un bombero cumple varias condiciones, se muestra la de mayor prioridad: mayday > cancelado por bombero > inmóvil > térmica > sin reporte > batería baja > OK. Las demás se ven como insignias secundarias. | Poner "sin reporte" antes de "inmóvil" | La inmovilidad y la temperatura son alertas concretas que envía el propio wearable; la falta de reporte puede deberse a la radio. La insignia secundaria evita perder la otra condición | Aprobada por el autor 30-11; precisa SW-CON-03 |
| D44 | Varios maydays simultáneos se muestran como banners apilados, cada uno con sus acciones: primero los activos sin reconocer y luego por antigüedad. | Un solo banner con un contador "+N maydays" | SIS-CON-02 pide nombre, cuadrilla y última posición de cada alarma; un contador esconde esa información en el momento más crítico | Aprobada por el autor 30-11; precisa SIS-CON-02 |
| D45 | En el navegador de la laptop, si la interfaz se recarga con un incidente abierto, vuelve directo a la vista operativa (el perfil queda guardado en la sesión del navegador) y muestra un chip permanente "Activar sonido" en la barra superior hasta el primer toque. En la app de la tablet el audio se habilita sin toque (D40). | Volver a pedir el perfil al recargar para desbloquear el audio | Los navegadores bloquean el sonido sin una interacción previa; volver a pedir el perfil chocaría con SW-UI-08. El chip deja visible que el sonido está apagado | Aprobada por el autor 30-11; precisa SW-UI-09 |
| D46 | La posición del puesto de mando y de cada repetidor sale del GNSS del nodo en modo infraestructura, si el firmware la emite. Si no la emite, o falta el fix, el operador de RF la marca a mano en el mapa. | Marcarla siempre a mano | Menos pasos en el despliegue, con un respaldo manual que no depende del firmware ni del cielo visible | Aprobada por el autor 30-11; precisa SW-UI-05; queda por confirmar con el firmware |
| D47 | Un paquete de un nodo no registrado se recibe y se guarda con su node\_id de origen, y sus alertas (incluido el mayday) llegan a la interfaz como de un equipo no identificado. El CI identifica qué equipo es (uno registrado cuyo node\_id cambió, o uno nuevo) y a quién pertenece, según un protocolo para estos casos (protocolo-nodo-no-identificado.md, en propuesta) | Descartar el paquete; darlo de alta automáticamente con una etiqueta inventada | Un mayday no se pierde por un problema de registro; la identidad la confirma una persona | Aprobada por el autor 01-12; el protocolo, por aprobar; precisa D27 |
| D48 | Un mayday recibido sin incidente abierto se acepta y se gestiona igual (reconocer, cerrar con "Confirmado por") | Ignorarlo hasta que se abra un incidente | Una emergencia no espera a la apertura formal del incidente | Aprobada por el autor 01-12 |
| D49 | No se puede cerrar un incidente con maydays sin cerrar: activos, reconocidos o cancelados por el bombero, incluidos los que llegaron sin incidente | Cerrar igual y dejar la alarma abierta | Precisa D31: el mayday solo se cierra con "Emergencia superada"; cerrar el incidente no puede esconderlo | Aprobada por el autor 01-12 ("activos" = "sin cerrar", confirmado 01-12) |
| D50 | Cada mayday lleva un id aleatorio de 32 bits que el wearable genera en cada activación y repite en todas sus copias (reintentos, repeticiones cada T\_latido y difusión de respaldo) y en su cancelación. El servidor identifica cada mayday por (node\_id, id) y aplica cuatro reglas: (1) mayday con clave nueva, alarma nueva; (2) mayday con clave conocida, es una copia: no crea otra alarma ni reabre una cerrada; (3) cancelación con clave conocida, cancela esa alarma y ninguna otra, y si ya está cerrada no cambia nada; (4) cancelación de un mayday que nunca llegó, crea la alarma ya "cancelada por bombero", que se cierra con "Confirmado por" (D31) | Contador por equipo (repite ids si se reinicia sin guardarlo); hora GNSS de la activación (falla sin fix); sin id, asociando la cancelación a la alarma abierta del equipo | Una copia atrasada de la cancelación de un mayday anterior no puede cancelar uno nuevo del mismo bombero; las copias no duplican banners ni reabren alarmas; permite medir SIS-CON-02 con la primera copia | Aprobada por el autor 01-12; precisa B2, D28 y D31 |
| D51 | Contrato de los mensajes propios del puerto privado: se definen en un .proto propio (nanopb), con un campo de versión del formato y la hora de envío (0 = sin hora válida). La cancelación lleva la última posición conocida. El latido lleva el mayday activo (id), si lo hay; si el servidor no conoce ese id, crea la alarma (regla 1 de D50) | Estructura binaria empaquetada; cancelación sin posición; latido sin mayday | Meshtastic ya usa nanopb y el servidor ya depende de protobuf; la versión permite cambiar el formato sin romper la ingesta; si el mayday se pierde, la cancelación o el latido traen la posición y la evidencia | Aprobada por el autor 01-12; precisa B2 |
| D52 | El mayday activo (id, si fue cancelado y si llegó la confirmación) se guarda en memoria no volátil y sobrevive a un reinicio del wearable: al arrancar se retoma con el mismo id y sigue repitiéndose hasta la confirmación | Perder el mayday al reiniciar | Un reinicio en mitad de un mayday no puede dejar de repetirlo sin que el bombero lo sepa | Aprobada por el autor 01-12; precisa SW-CON-02 y SW-CON-05 |
| D53 | La alerta térmica es una condición: se muestra mientras la última temperatura interna informada por el wearable supere U\_term y termina cuando una lectura posterior no la supera | Dejarla fija hasta que un operador la reconozca; dejarla hasta el cierre del incidente | Igual que la batería baja, no exige una acción nueva en la interfaz. Requiere que la temperatura llegue de forma periódica y no solo con la alerta: si el firmware solo la envía al superar U\_term, la alerta no se apagaría nunca (H.1) | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SIS-CON-06 |
| D54 | Un wearable asignado del que todavía no llega ningún paquete se marca SIN REPORTE desde el primer momento, sin esperar K\_latido × T\_latido + T\_gracia | Contar el umbral desde la asignación | Un equipo que nunca reportó no ha demostrado que funciona: mostrarlo OK daría una seguridad sin respaldo | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SIS-CON-01 y D42 |
| D55 | Si un latido informa el estado local "inmóvil" y el servidor no tiene una inmovilidad vigente de ese wearable (por ejemplo, porque se perdió el mensaje de inmovilidad), la marca igual, como respaldo. La inmovilidad termina con un latido "en movimiento" o con una posición nueva a más de D\_mov (regla E4 del plan del prototipo) | Que solo el mensaje de inmovilidad la inicie | Igual que el mayday activo en el latido (D51): una alerta no se pierde porque se pierda un paquete. El formato del latido sigue pendiente (H.1) | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SIS-CON-03 y B2 |
| D56 | El tiempo desplegado de un bombero empieza cuando el CI despliega su cuadrilla en el software (acción "Desplegar") y termina cuando la repliega (acción "Replegar", por ejemplo al rotarla al PM); quien se suma a una cuadrilla ya desplegada cuenta desde que entra. La alerta de T\_zona solo corre mientras está desplegado. Cada despliegue y repliegue queda con hora y perfil | Contar desde la asignación al incidente (el enlace); marcar el despliegue bombero por bombero; contar hasta el cierre del incidente | El enlace y el despliegue no ocurren a la misma hora: un bombero puede esperar en el PM. Una sola acción por cuadrilla calza con el encabezado y la alerta "Rotar" de la maqueta, con menos toques en terreno | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SIS-CON-05 y B3 |
| D57 | Las cuadrillas se muestran en el orden que fija el CI: al armarlas quedan al final de la lista y el CI puede reordenarlas | Orden de creación fijo; orden por nombre | La lista refleja cómo el CI organiza el incidente | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SW-UI-06 y B3 |
| D58 | Cada despliegue de una cuadrilla parte de cero: al volver a desplegarla, el tiempo desplegado y la alerta de T\_zona cuentan desde el nuevo "Desplegar". Cada despliegue queda registrado con la cuadrilla, sus integrantes, la hora de salida, la de regreso y el tiempo total, y se exporta al cerrar el incidente | Acumular el tiempo de todos los despliegues del incidente | El repliegue suele ser para descansar o rotar. Además, en un incidente masivo con riesgo de saturar el canal de RF, la contabilidad puede pasar a ser por cuadrilla (un wearable a la cabeza y otro a la cola), y el registro de quién salió, cuándo y por cuánto tiempo no puede depender de que cada bombero lleve un wearable | Aprobada por el autor 01-12 (fase P2 del prototipo); precisa SIS-CON-05, SW-DAT-03, B3 y B4 |
| D59 | Si el CI cierra el incidente con cuadrillas todavía desplegadas, el sistema primero avisa cuáles son, con la hora de despliegue, los integrantes, la tarea y la zona aproximada (centro de las últimas posiciones de sus integrantes, en UTM). Solo con la confirmación del operador cierra el incidente y registra cada cuadrilla como replegada a la hora del cierre, con el perfil de quien cierra, en la bitácora y en el registro de despliegues (D58). La misma regla vale para disolver una cuadrilla desplegada | Cerrar el despliegue sin avisar; rechazar el cierre hasta que el CI repliegue cada cuadrilla a mano | El CI ve quién sigue en terreno antes de cerrar, y el registro de despliegues queda completo sin un paso extra | Aprobada por el autor 01-12 (fase P3 del prototipo); resuelve un pendiente de H.1 y precisa B4 |
| D60 | Los mensajes propios usan el puerto privado 300 de Meshtastic | PRIVATE\_APP (256), el que usan por defecto las aplicaciones de prueba; 257 (ATAK\_FORWARDER) | En la 2.7.26 el rango privado va de 256 a 511 y solo el 256 y el 257 tienen uso (portnums.proto). El gateway entrega al servidor cualquier puerto dirigido a él o difundido (RoutingModule.cpp), y la librería de Python lo publica en meshtastic.receive.data.300 con el payload en bytes | Aprobada por el autor 01-12 (chat de firmware, bloque A); resuelve un pendiente de H.1; precisa B2 |
| D61 | La temperatura interna viaja en el latido, en décimas de °C, cada T\_latido, desde todo nodo que tenga sensor; DeviceMetrics no la lleva. El mensaje de alerta térmica se sigue enviando al superar U\_term, como aviso inmediato | EnvironmentMetrics.temperature cada T\_tel; solo la alerta térmica | Con la fórmula de Semtech y MediumFast, el campo suma 3 bytes, a lo más un bloque de 5 símbolos (\~10 ms) por latido: ≤ 0,34 % del canal por salto con 20 wearables, frente a \~1,1 % y un paquete más que puede chocar con EnvironmentMetrics. La 2.7.26 no lee la temperatura interna del nRF52840 en ningún módulo, así que EnvironmentMetrics exigiría escribir un sensor nuevo. Una lectura cada 60 s cumple D53; la alerta sola no la cumple | Aprobada por el autor 01-12 (chat de firmware, bloque A); corrige B2; precisa SW-ENE-01, SIS-CON-06 y D53 |
| D62 | Formato 1 de los mensajes propios (proto/lorabeacon.proto). Un sobre común lleva la versión del formato, la hora de envío (UTC en segundos; 0 = sin hora) y un solo cuerpo: mayday, cancelación, latido, inmovilidad o térmica. La última posición conocida lleva la hora de su fix (0 = sin hora) y falta si el nodo no tuvo fix desde que arrancó. El mayday y la cancelación llevan el número de envío (0 = el primero; +1 por cada repetición del firmware). El latido lleva el modo, el estado local (sin dato, en movimiento, quieto, inmóvil), un contador que parte en 0 al arrancar (si baja, el equipo se reinició), si tiene la clave del gateway, el mayday activo solo mientras no esté cancelado (0 = ninguno) y la temperatura (D61). La inmovilidad lleva los segundos sin movimiento y la hora del último movimiento. El mayday\_id nunca es 0. Si llega un formato mayor, el servidor intenta decodificarlo igual y lo registra: nunca descarta un mayday por la versión. El mayday y la cancelación se envían con want\_ack y sin want\_response | Estructura binaria empaquetada (D51); un puerto por mensaje; solo la hora de inicio en la inmovilidad; latido con el id de un mayday ya cancelado | Un solo decodificador, con la versión y la hora una sola vez. Los segundos sin movimiento y el número de envío sirven sin hora válida. Un id ya cancelado en el latido contaría como copia del mayday (regla 2 de D50). Sin want\_response, porque el gateway no tiene un módulo para el puerto y respondería con un NAK (MeshModule.cpp, 2.7.26). Tamaños con datos de ejemplo: mayday y cancelación 34–36 bytes; latido 17–26; inmovilidad 17; térmica 12 | Aprobada por el autor 01-12 (chat de firmware, bloque A); precisa D50, D51, D55 y B2; resuelve la hora del fix de la última posición (H.1) |
| D63 | Desenlazar un equipo (terminar su enlace con un bombero en el incidente) exige un motivo (el bombero sale del incidente o fue un error de enlace) y saca al bombero de la lista y de su cuadrilla a esa hora. Si está en una cuadrilla desplegada o SIN REPORTE, el sistema avisa primero (cuadrilla, desde cuándo está desplegado, estado, último contacto y última posición) y desenlaza solo con la confirmación del operador. Si el equipo tiene un mayday sin cerrar, el sistema lo informa y no desenlaza hasta que el mayday se cierre con "Emergencia superada". El cambio de equipo de un bombero que sigue en el incidente es una acción aparte, que conserva su cuadrilla, su rol de líder y su tiempo desplegado. La alarma de un equipo ya desenlazado muestra a su último usuario y la hora del desenlace | Desenlazar sin motivo ni aviso, dejando abierta la pertenencia a la cuadrilla; rechazar el desenlace mientras el bombero esté en una cuadrilla desplegada; cambiar de equipo desenlazando y volviendo a enlazar | Desenlazar es la única acción que saca a una persona de la lista: no puede ocultar un SIN REPORTE ni a alguien en emergencia. Rehacer el enlace para cambiar de equipo duplicaba a la persona en el registro y reiniciaba su tiempo desplegado, lo que apagaba la alerta de T\_zona | Aprobada por el autor 01-12 (fase P3 del prototipo); precisa B4 |
| D64 | La llegada de un bombero al incidente (SIS-CON-04, SCI 211) es el primer paquete de cualquiera de sus equipos en el incidente: un cambio de equipo (D63) no crea una segunda llegada. La primera recepción de cada nodo se registra aparte, para la vista técnica de RF | Llegada por nodo (texto anterior de SIS-CON-04); llegada a la hora del enlace | El SCI 211 controla personas, no equipos. Contar desde el enlace daría por llegado a un equipo que nunca reportó (D54) | Aprobada por el autor 01-12 (revisión de coherencia antes de la fase P4); ajusta SIS-CON-04 y el ajuste A12 del plan del prototipo |
| D65 | Los banners de mayday apilados (D44) se ordenan por grupo: primero los activos sin reconocer, luego los reconocidos y al final los cancelados por el bombero; dentro de cada grupo, el más antiguo arriba | Activos primero y el resto del más nuevo al más antiguo; activos primero y el resto mezclado | Precisa D44, que no decía el sentido de la antigüedad ni el lugar de los cancelados. El más antiguo lleva más tiempo esperando | Aprobada por el autor 01-12 (revisión de coherencia antes de la fase P4); precisa D44 |
| D66 | El contador de mayday de la barra superior cuenta las alarmas sin cerrar (activas, reconocidas o canceladas por el bombero), tengan o no un bombero asociado (D47, D48). El contador "en alerta" cuenta los bomberos sin reporte, inmóviles, con alerta térmica o con batería baja; no incluye la alerta de T\_zona ni los equipos sin enlazar | Contar bomberos por estado (como la maqueta); sumar T\_zona a "en alerta" | Un mayday de un nodo no identificado o sin incidente no tiene bombero: contado por bombero, no subiría el contador | Aprobada por el autor 01-12 (revisión de coherencia antes de la fase P4); precisa SIS-CON-02 |
| D67 | La antigüedad de la última posición del mayday y de la cancelación se calcula con el desfase medido en el reloj del nodo: hora de recepción en el servidor − (hora de envío − hora del fix). Si falta la hora de envío o la del fix, o la diferencia es negativa, la antigüedad es desconocida. Con la hora conocida, esa posición reemplaza a una más antigua del mismo equipo; nunca termina una inmovilidad | Usar la hora del fix directamente contra el reloj del servidor; ignorar la hora del fix | Sin internet, el reloj de la laptop puede no coincidir con el GNSS: restar horas de dos relojes daría antigüedades falsas o negativas. La diferencia medida en un solo reloj no depende de ese desfase | Aprobada por el autor 01-12 (revisión de coherencia antes de la fase P4); precisa D62 y SIS-UBI-02 |
| D68 | Precisa D63: con un mayday sin cerrar de un equipo, tampoco se cambia ese equipo ni se reasigna a otra persona hasta cerrarlo con "Emergencia superada". Reasignar un equipo a otra persona es un desenlace por error de enlace: la persona anterior sale de su cuadrilla, con el mismo aviso y confirmación | Permitir el cambio y la reasignación con un mayday abierto; reasignar sin sacar a la persona anterior de su cuadrilla | Las mismas razones de D63: una persona en emergencia no sale de la lista, y la cuadrilla no puede contar a alguien que ya no lleva el equipo | Aprobada por el autor 01-12 (revisión de coherencia antes de la fase P4); precisa D63 |
| D69 | El firmware propio vive en un fork de meshtastic/firmware (GPL-3.0), incluido en este repositorio como submódulo firmware/ fijado a un commit, en la rama lb/2.7.26 creada desde la etiqueta v2.7.26.54e0d8d. El código propio va en src/modules/lorabeacon/ y cada archivo de Meshtastic que se toca se anota en plan-firmware.md. Quien reciba un equipo debe poder recibir el código fuente del fork | Copiar el árbol del firmware en este repositorio; parches aplicados sobre la etiqueta al compilar | Cada commit del repositorio fija la versión exacta del firmware. La GPL-3.0 queda en su propio repositorio, sin mezclarse con la tesis. Pasar a la 2.8 (D21) es un rebase de una rama corta, no un merge manual. Un parche se rompe con cualquier cambio de contexto | Aprobada por el autor 01-12 (chat de firmware, plan de firmware P-F1); precisa D21 |
| D70 | El firmware se compila con PlatformIO, el sistema de Meshtastic, en un entorno rak4631\_lorabeacon que extiende rak4631 y agrega LORABEACON=1. Se carga copiando el .uf2 al equipo y se identifica como 2.7.26-lb.N. Las pruebas nativas (Unity) corren en Docker o en la integración continua del fork (GitHub Actions), que compila y prueba en cada push | Compilar solo en la laptop, sin integración continua; un sistema de compilación distinto del de Meshtastic | Las dependencias quedan fijadas por los .ini de Meshtastic (nanopb 0.4.9.1). Las pruebas nativas no corren directo en Windows. Si el fork es privado, la integración continua consume minutos de la cuota | Aprobada por el autor 01-12 (chat de firmware, plan de firmware P-F2); precisa D69 |
| D71 | La fuente única del contrato de los mensajes propios es proto/ de este repositorio (lorabeacon.proto y los vectores). El fork guarda una copia junto con el código nanopb generado, y su prueba nativa exige que cada vector salga con los mismos bytes. Con el submódulo presente, una verificación de este repositorio compara las copias y falla si difieren | El .proto en el fork y una copia en el servidor; dos copias sin verificación | El contrato es entre el firmware y el servidor y no pertenece a ninguno de los dos. La integración continua del fork no depende de este repositorio, y una copia desactualizada no pasa sin que se note | Aprobada por el autor 01-12 (chat de firmware, plan de firmware P-F3); precisa D51 y D62 |
| D72 | Configuración versionada de los nodos: config/nodos/ con un archivo por modo (región ANZ, MediumFast, rol, intervalos y potencia), aplicada por USB con scripts/configurar\_nodo.py y la librería meshtastic. El script aplica primero el rol y después rebroadcast\_mode, relee la configuración y falla si encuentra el canal por defecto, una potencia sobre la permitida o un repetidor sin ALL. El inventario etiqueta ↔ node\_id va en config/nodos/inventario.csv, sin datos personales. La clave del canal va en config/canal.local.toml o en LORA\_BEACON\_PSK, nunca versionada. Región, preset y nombre del canal se fijan al compilar (userPrefs), sin la clave. El módulo propio limita la potencia a 22 dBm al arrancar | Configurar a mano con la app o la CLI; fijar también la clave al compilar | SIS-MNT-02: cada equipo queda igual y se comprueba. Un equipo recién cargado no transmite en el canal por defecto ni fuera de ANZ. La clave dentro del binario quedaría en un archivo versionado del fork. En el RAK4631 el driver ya limita el SX1262 a 22 dBm (SX126xInterface.cpp, 2.7.26): el límite propio deja el tope explícito si cambia la plataforma, y el EIRP con antenas de mayor ganancia queda en H.1 | Aprobada por el autor 01-12 (chat de firmware, plan de firmware P-F4); precisa SIS-MNT-02, D1 y D19 |
| D73 | Una compilación de pruebas (LB\_PRUEBAS) permite disparar el mayday por el puerto serie, para medir la latencia con el wearable y el gateway conectados a la misma laptop. Nunca va en la compilación de operación. El mecanismo exacto del disparo se define en la fase FW3 | Sincronizar los relojes por GNSS; medir con el botón y un cronómetro | Con un solo reloj, la latencia de G1 no depende del desfase entre relojes. En la compilación de operación, un disparo por el serie permitiría un mayday falso | Aprobada por el autor 01-12 (chat de firmware, plan de firmware P-F5); precisa G1 |
| D74 | El mínimo de integrantes de una cuadrilla es un parámetro, N\_mín\_cuadrilla, con valor inicial 5 (tabla 4.1), por validar con el CI. Cualquier bombero puede acompañar a un nodo sin enlazar (ajuste A11 del plan). Cómo se aplica a una cuadrilla con menos integrantes se define en la fase P5, sin contradecir D32 | Sin mínimo hasta validarlo con el GTO; el compañero solo entre los bomberos en el PM (maqueta) | SW-ASG-05 pide que nadie salga solo; con un valor inicial se construye y se prueba la regla mientras se valida | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); precisa SW-ASG-05; el valor queda PV |
| D75 | Precisa D66: un bombero en mayday también suma al contador "en alerta" (además del contador de mayday). Los contadores de la barra superior solo informan: no filtran la lista ni el mapa | Dejar al bombero en mayday fuera de "en alerta"; contadores que filtran la lista | Un bombero en mayday está en alerta: restarlo haría bajar el contador en la peor situación. Un filtro olvidado puede esconder a alguien de la lista (SIS-UI-01) | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); precisa D66 |
| D76 | Cambia D46 para el puesto de mando: su posición se marca a mano en el mapa, y la interfaz ofrece tomarla del GNSS del nodo gateway. Para eso, el firmware del nodo en modo infraestructura conectado como gateway entrega su posición GNSS al servidor. Los repetidores siguen D46 (GNSS si el firmware la emite; marca manual de respaldo) | Mantener D46 también para el PM (GNSS primero); marcar el PM siempre a mano, sin la opción del GNSS | El PM es la referencia de la distancia y el rumbo del banner de mayday: su posición la fija una persona, y el GNSS del gateway evita estimarla a ojo cuando hay fix | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); cambia D46 para el PM; precisa SW-UI-05; requisito para el firmware en H.1 |
| D77 | Se aprueba el protocolo de nodo no identificado (protocolo-nodo-no-identificado.md, versión 1.0), que precisa D47: el nodo se muestra desde el primer paquete que se descifra; sección "No identificados", marcador "?" y banner "Equipo no identificado · !node\_id"; una pista automática sugiere un cambio de node\_id sin decidirlo; la acción "Identificar nodo" lo registra como un equipo registrado o uno nuevo, con hora y perfil; un nodo se puede marcar como "ajeno" y pasa a una sección plegada, pero sus maydays nunca se ocultan. Requisito nuevo SW-ASG-06 | Ocultar del todo un nodo ajeno; esperar varios paquetes antes de mostrarlo; identificar sin pista | Con el canal cifrado, un paquete que se descifra no es ruido. Plegar sin ocultar ordena la lista sin arriesgar un mayday. La pista acorta la identificación y la decide una persona | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); precisa D47; si cada compañía tiene su propia clave de canal queda PV con el GTO |
| D78 | La lista de personal no cambia de alto ni lleva casillas ni barras de acción. Los avisos de nodos "No identificados" y de equipos "sin enlazar" van en la columna del mapa, bajo los banners de mayday, como avisos compactos. "Armar cuadrilla" va en la columna del mapa y abre un modal con filas de al menos 48 px, usable con guantes, donde se eligen los integrantes; también se abre desde la tarjeta de inspección de un bombero, en el mapa o en la lista (SW-ASG-01). Los encabezados de cuadrilla conservan su alto | Achicar los encabezados de cuadrilla; dejar que la lista se desplace con las alertas fijas arriba | SIS-UI-01 exige ver a todo el personal sin desplazamiento. Un aviso dentro de la lista empuja las filas cuando el CI está bajo presión. Las filas de 28 px cumplen el tamaño mínimo de WCAG 2.2 (2.5.8, 24 px) pero no el ampliado (2.5.5, 44 px): la selección se hace en el modal | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); precisa SIS-UI-01 y SW-ASG-01; ajusta A10 y A25 del plan |
| D79 | El alta de los equipos reales en el servidor importa el inventario etiqueta ↔ node\_id de config/nodos/inventario.csv (D72). Para probar la ingesta sin hardware, un gateway virtual (un proceso aparte que se presenta como un nodo Meshtastic por TCP) envía latidos y maydays de al menos 10 equipos con el formato 1 (D62), a una tasa realista para MediumFast; el servidor lo usa con el mismo adaptador que el gateway USB. Con el gateway virtual, la interfaz muestra "DATOS SIMULADOS" igual que con --demo. La fase P8 del prototipo se divide en P8a (sin hardware) y P8b (nodos reales) | Probar la ingesta solo con nodos reales; ampliar el simulador interno de --demo | El simulador de --demo entrega eventos ya normalizados y no prueba el adaptador ni el decodificador. El gateway virtual permite avanzar sin esperar T1.1 y probar la carga y el alta | Aprobada por el autor 01-12 (cierre de la fase P4 del prototipo); responde la pregunta 9 del plan; precisa SIS-SEG-01 |
| D80 | Precisa D74: una cuadrilla con menos de N\_mín\_cuadrilla integrantes se puede armar y desplegar; la interfaz avisa, con la cantidad que tiene y el mínimo, sin bloquear. El aviso queda en la bitácora junto con el despliegue | Impedir el despliegue hasta completar el mínimo | D32 y SIS-CON-07: los avisos nunca bloquean. En terreno, quien decide si una cuadrilla chica sale es el CI | Aprobada por el autor 01-12 (antes de la fase P5 del prototipo); precisa D74 y SW-ASG-05 |
| D81 | Las acciones de una cuadrilla (Desplegar o Replegar, Editar, Subir y Bajar en la lista, Disolver) van en una tarjeta de cuadrilla en la columna del mapa, que se abre al tocar su encabezado. El encabezado conserva sus 32 px y muestra solo el nombre, la tarea, "Rotar" y el tiempo desplegado o "Replegada" | Un botón chico (\~24 px) "Desplegar"/"Replegar" dentro del encabezado | D78 fija el alto del encabezado y los botones deben medir al menos 44 px (D34, maqueta); la tarjeta repite el patrón de la tarjeta de inspección del bombero | Aprobada por el autor 01-12 (fase P5 del prototipo); precisa D56, D57 y D78 |
| D82 | Precisa SW-ASG-05: el modal del nodo sin enlazar ofrece "Enlazar y armar" (la cuadrilla nueva queda replegada en el PM) y "Enlazar y desplegar" (la despliega en la misma acción). Exige el nombre y al menos un compañero, que puede ser cualquier bombero enlazado (A11); bajo N\_mín\_cuadrilla avisa sin bloquear (D80) | Solo "Enlazar y desplegar" (maqueta); solo armar y desplegar después desde la cuadrilla | El bombero que llega tarde suele salir de inmediato con su compañero, pero el CI puede querer esperar; nadie sale solo (D32) | Aprobada por el autor 01-12 (fase P5 del prototipo); precisa SW-ASG-05, D74 y D80 |
| D83 | Precisa D77: la marca "ajeno" de un nodo no identificado vale hasta que alguien la deshaga, también en los incidentes siguientes. Se guarda en la bitácora (marcar y desmarcar, con hora y perfil) y manda la última entrada de cada node\_id; B3 no cambia | La marca vale solo durante el incidente abierto | Un nodo de otra compañía suele reaparecer en el incidente siguiente; la bitácora conserva la historia completa de la marca | Aprobada por el autor 01-12 (fase P5 del prototipo); precisa D77 |
| D84 | B4 agrega "Disolver cuadrilla": sus integrantes quedan sin cuadrilla, en el PM, y siguen en la lista. Si está desplegada, el sistema muestra el aviso de D59 y la repliega a esa hora solo con la confirmación del operador | Sin disolver en V1: una cuadrilla vaciada queda en la lista hasta el cierre | Una cuadrilla vacía ocupa un encabezado de 32 px y le quita alto a la lista (SIS-UI-01) | Aprobada por el autor 01-12 (fase P5 del prototipo); precisa B4 y D59 |
| D85 | Mapa offline de la zona (SW-UI-04, SW-UI-11): mapa base vectorial de OpenStreetMap (recorte del build diario de Protomaps; ODbL, con atribución) y relieve de Mapterhorn (Copernicus DEM GLO-30 en Chile, 30 m; licencia libre de Copernicus, con atribución), cada uno en un archivo PMTiles por zona, generados antes del incidente con un script. La interfaz dibuja caminos, cauces y nombres, y genera en el navegador las curvas de nivel y el sombreado desde el relieve. Sin mapa de la zona, la grilla UTM (D36) | Solo OpenStreetMap, sin curvas ni sombreado; solo el relieve, sin caminos ni nombres | Caminos, quebradas y nombres sirven para orientarse y las curvas muestran el terreno (SW-UI-11); ambas fuentes permiten descargar un recorte y usarlo sin conexión, con atribución. Las curvas generadas en la interfaz se recolorean en modo claro y oscuro (D34) sin otro archivo | Aprobada por el autor 02-12 (fase P6 del prototipo); precisa D39 y SW-UI-04 |
| D86 | Precisa D76: el PM aparece solo en el mapa, en la posición GNSS del gateway, apenas el servidor la recibe. Al tocar el ícono del PM se abre un solo diálogo para corregirla; la posición corregida manda desde ese momento (el GNSS del gateway ya no la mueve) y el mismo diálogo ofrece volver a la del gateway. Cada cambio queda en la bitácora con hora y perfil | Marcar el PM siempre a mano, con la opción del GNSS (D76 sin cambios); usar siempre el GNSS del gateway, sin edición | Con fix en el gateway, el PM queda ubicado sin que nadie lo marque; si el gateway no está donde se tomó el mando, el CI lo corrige en un paso. Una corrección a mano no se pierde con el siguiente paquete del gateway | Aprobada por el autor 02-12 (cierre de la fase P6 del prototipo); precisa D76 y SW-UI-05; se implementa en P7 |
| D87 | Precisa D85: el mapa offline de la zona suma una capa satelital opcional, `<zona>.satelite.pmtiles`, generada antes del incidente con un script desde Sentinel-2 L2A en color verdadero (Copernicus, 10 m; acceso libre, con el aviso "Contains modified Copernicus Sentinel data [año]"), en teselas WebP hasta el zoom 14. La interfaz ofrece la vista "Mapa / Satélite" con botones de 44 px: la imagen reemplaza el suelo, el uso urbano, el agua y el sombreado, va atenuada (más en modo oscuro) y conserva encima cauces, curvas, caminos, nombres y marcadores. La elección se guarda en cada equipo, como el tema. Sin la capa, la interfaz no muestra el selector | Mosaico Sentinel-2 cloudless de EOX; imágenes de Esri, Google o Bing; imagen de 1 a 2 m | La imagen muestra la vegetación (combustible), las cicatrices de incendios anteriores, los cortafuegos y las huellas que OSM no tiene. El mosaico de EOX es gratis solo para uso no comercial y prohíbe redistribuir, lo que choca con la orientación a producto; Esri, Google y Bing no permiten guardar sus teselas para usarlas sin conexión; una imagen libre de 1 a 2 m no existe para Chile, y pesaría de 30 a 230 MB por zona frente a 1 a 5 MB con 10 m | Aprobada por el autor 02-12 (cierre de la fase P6 del prototipo); precisa D85, SW-UI-04 y SW-UI-11 |
| D88 | Precisa D86 y SW-UI-05 (cierra la pregunta 11 del plan del prototipo): cuando el nodo gateway aún no informa posición GNSS, la vista operativa muestra la acción "+ Marcar PM" y el operador fija la posición del puesto de mando a mano (en coordenadas UTM o marcando el punto en el mapa); cuando llega o existe posición GNSS del gateway, el mismo diálogo ofrece volver a ella. Cada cambio queda en la bitácora con hora y perfil | Bloquear la ubicación del PM hasta recibir GNSS del gateway; pedir la coordenada al abrir el incidente | Si el gateway no tiene fix al abrir el incidente (bajo techo o en prueba), el PM no puede quedar bloqueado ni obligar a adivinar coordenadas antes de operar | Aprobada por el autor 03-12 (fase P7 del prototipo); precisa D86 y SW-UI-05 |
| D89 | Operación en una o dos pantallas y paneles 1 / 2 / 3: la interfaz organiza la operación en tres paneles sincronizados por SSE contra el servidor local: Panel 1 (mapa principal y vista operativa actual, sin alterar sus controles ni su lista de 480 px), Panel 2 (asignación de personal con columna de bomberos sin cuadrilla —que se oculta cuando queda vacía para dar todo el ancho a las tarjetas, dejando una franja receptora para devolver al PM— y tarjetas por cuadrilla con nombre, función/tarea, ubicación general en UTM respecto del PM, despliegue/Rotar e integrantes con id de equipo, nombre y estado por forma + color; admite arrastrar y soltar en escritorio y botones ≥ 44–48 px para guantes, pidiendo confirmación rápida antes de mover a quien está en una cuadrilla desplegada o es su líder; un mayday resalta toda la tarjeta de la cuadrilla en rojo de alarma manteniendo el banner en el mapa principal) y Panel 3 (vista técnica de RF, `PanelRF`). En el modo por defecto de 1 pantalla (laptop o tablet), la barra superior de 56 px integra el selector Mapa \| Cuadrillas \| RF conservando los 744 px de alto para ver a los 20 bomberos sin desplazamiento (SIS-UI-01), junto con el acceso para abrir o pasar a Pantalla 2 (también elegible al entrar por perfil). En 2 pantallas (ventana dividida en laptop o tablet + laptop en la red local con `--lan`), cuando el servidor detecta al menos una Pantalla 2 conectada por SSE, Pantalla 1 expande automáticamente el mapa ocultando la lista lateral (con anulación manual Mostrar lista / Ocultar lista) y, si Pantalla 2 se desconecta, cae sola al modo por defecto de 1 pantalla; Pantalla 2 muestra los Paneles 2 y 3 en pestañas (con opción de vista dividida desde 1440 px) y mantiene el beep sonoro del mayday solo en Pantalla 1 | Montar un servidor separado en el router para sincronizar tablet y laptop; quitar la lista de Panel 1 de forma fija sin respaldo si cae Pantalla 2; duplicar el beep sonoro en ambas pantallas | FastAPI ya sincroniza múltiples clientes por SSE sin servidor extra; la confirmación al mover desde una cuadrilla desplegada o al líder cuida el registro de despliegues (D56, D58, D59) y la lista de 480 px recuperable al desconectar Pantalla 2 protege SIS-UI-01; el selector integrado en la barra de 56 px conserva el alto sin scroll | Aprobada por el autor 03-12; precisa SW-UI-01, SW-UI-03, SW-UI-06, SW-UI-09 y SIS-UI-01 |

## Anexo G. Referencias

Fuentes citadas en esta versión. Las marcadas "del plan" se consultaron para el plan de desarrollo original (consultadas el 26-11-2026).

**Normas y regulación**

- ISO/IEC/IEEE 29148:2018, Systems and software engineering — Life cycle processes — Requirements engineering (acceso pagado).
- SUBTEL, Resolución 1985 refundida, equipos de alcance reducido (del plan).
- Ley 21.719 de protección de datos personales: rige desde el 15-10-2027 según la [Ley 21.855](https://www.diariooficial.interior.gob.cl/publicaciones/2026/11/23/44606/01/2907953.pdf) (Diario Oficial, 23-11-2026).
- Bomberos de Chile, Guía SCI, Anexo 2: contabilidad de personal (del plan).
- Bomberos de Chile, [Resolución SCI Nº 20-01](https://www.bomberos.cl/images/mini_sitio_sno/sci/descargas/Resolucion%20SCI%20N%C2%BA20-01.pdf).

**Formularios SCI (ejemplos de CONAFOR, México; por contrastar con el formato chileno)**

- [SCI 211 Control de recursos](https://idefor.cnf.gob.mx/documents/2984/download).
- [SCI 204 Asignaciones tácticas](https://idefor.cnf.gob.mx/documents/2964/download).

**Radio y Meshtastic**

- Hernández Ortiz, Quiroz Puentes y Rugeles (2026). [Resilience Analysis in Off-Grid LoRa Mesh Networks: Evaluation of Meshtastic Profiles in Long-Range Propagation Scenarios](https://arxiv.org/html/2605.17063v1). arXiv:2605.17063v1, preprint sin revisión de pares.
- Meshtastic, [Telemetry Module Configuration](https://meshtastic.org/docs/configuration/module/telemetry/).
- Meshtastic, [Device Configuration (roles)](https://meshtastic.org/docs/settings/config/device).
- Meshtastic, configuración de posición y región LoRa por país (del plan).

**Hardware de la PCB propia (consultadas el 28-11-2026)**

- Qorvo, [DW3110](https://www.qorvo.com/products/p/DW3110) (1 puerto de antena, sin PDoA) y [DW3120](https://www.qorvo.com/products/p/DW3120) (2 puertos, con PDoA).
- Qorvo, [DWM3001C](https://qorvo.com/products/p/DWM3001C) y [QM33120WDK1](https://www.qorvo.com/products/p/QM33120WDK1).
- RAKwireless, [RAK4630 Datasheet](https://docs.rakwireless.com/product-categories/wisduo/rak4630-module/datasheet/).
- Semtech, [SX1262 Recommendations for Best Performance](https://cdn.sparkfun.com/assets/f/f/b/4/2/SX1262_AN-Recommendations_for_Best_Performance.pdf).
- Analog Devices, [MAX17260](https://www.analog.com/en/products/max17260.html) (admite LiFePO4).

**Bomberos, térmica y búsqueda (del plan)**

- NIST TN 1850, radios a temperatura elevada.
- DHS, baterías para equipos de bomberos; DHS, sistema de proximidad UWB para RIT.
- Margiani et al., AoA y distancia UWB; Tiemann et al., CELIDON.
- New Jersey, guías de entrenamiento RIC; Fire Engineering, búsqueda con cuerda y sistemas de contabilidad (Project Mayday).
- Jiang et al., CHI 2004, pantallas para el CI.
- ANB, malla curricular 2025–2028 (curso RIT).

## Anexo H. Pendientes y registro de cambios

La versión 1.0 requiere cerrar al menos los pendientes de diseño V1.

### H.1 Pendientes de diseño

- [x] Ajustar los hitos del plan a V1, V2 y V3, manteniendo H2, H3 y H4 dentro de la tesis (documento de hitos, 27-11-2026).
- [ ] Definir el montaje forestal con voluntarios y líderes del GTO y autoridades del cuerpo; evaluar la mochila de hidratación (SIS-SEG-02). Se desarrollará en una reunión con la operativa del GTO forestal.
- [ ] Obtener el formato oficial de los formularios SCI 211 y 204 de Bomberos de Chile (SIS-DAT-02). Se consultará en la misma reunión con el GTO.
- [x] Valores ambientales aprobados por el autor el 27-11-2026 (SIS-AMB-01 a 04).
- [ ] Cerrar los huecos de la ficha A.1: sensor de temperatura, botón, indicador y selector de modo. Se trabaja en un chat aparte.
- [ ] Confirmar el rol Meshtastic del gateway y la lectura del selector en el firmware (SW-INT-01). Se trabaja en un chat aparte.
- [x] ~~Fijar el puerto privado de los mensajes propios (Anexo B2)~~: puerto 300 (D60).
- [x] Definido por el autor el 29-11: "condiciones actuales" incluye terreno y clima.
- [ ] Definir cómo entran terreno y clima sin internet (mapa topográfico descargado; clima anotado por el CI o medido por una estación portátil) y si se necesitan requisitos nuevos. Terreno: resuelto el 02-12 con D85, sin requisitos nuevos (pendiente de conciliar con la ERS viva). Clima manual (A15): implementado el 03-12 en P7; queda pendiente la integración automática con la estación portátil (D35, línea de abajo).
- [x] Ancla de acceso: resuelto el 30-11 (D38). Pasa a brainstorming por baja factibilidad física; H2 sale de la tesis y NEC-13 se cubre con registro manual en la tablet (SIS-UBI-08).
- [x] Ajustes a R2, R3, R4, R5, R8, R9 y R16 aprobados por el autor el 27-11-2026 (Anexo E).

* [x] Última entrada del mayday (SIS-CON-02): resuelto el 30-11, sale del registro manual de V2 (D38, SIS-UBI-08).
* [ ] Brechas del traspaso de UI: zonas de seguridad y rutas de escape (LCES), valor por defecto de T\_zona, pantalla de elección de perfil y pantalla previa al despliegue.
* [ ] Comprar 4 nodos de carga con la Etapa 3 antes de T2.2 (D26).
* [ ] Elegir la caja comercial IP67 del escenario forestal y cotizar el ULTEM 9085 para estructural (D25).
* [ ] Probar en banco que el mayday directo falla sin la clave del gateway y que la difusión de respaldo llega (D28).
* [ ] Verificar los conectores de los módulos WisBlock para la base propia (ficha A.2).

- [ ] T\_zona por defecto, a validar con CI (T0.6).
- [ ] Mínimo de integrantes por cuadrilla (D32).
- [ ] Zona UTM y dígitos de las coordenadas (D36, SIS-UBI-07).
- [ ] Patrones de vibración o tono distintos para "mayday enviado" y "mayday cancelado": propuesta pendiente del autor (SIS-UI-03).
- [ ] Validar T\_cancel y T\_bloqueo en T1.6 (SIS-UI-06).
- [ ] Verificar en la app de la tablet y en el navegador de la laptop que el beep suena desde el primer mayday: en la laptop, el audio se habilita al elegir el perfil y, tras una recarga, con el chip "Activar sonido" (D45); en la tablet, con el ajuste nativo de la app (SW-UI-09; inferencia).
- [ ] Modelo, conexión e integración automática o manual de la estación meteorológica (D35, SW-UI-11).
- [x] Elegir entre interfaz sin service worker y HTTPS con una CA local: resuelto el 30-11 con D40 (app Android para la tablet, localhost para la laptop).
- [x] Fijar la tolerancia de "sin reporte": resuelto el 30-11 con D42 (K\_latido = 2, T\_gracia = 15 s; se validan en T1.5 y T2.1).
- [ ] Verificar el router o hotspot del puesto de mando: equipo, quién lo administra y si tiene conexión 4G. El sistema puede compartirlo, pero no debe depender de su internet (informacion-por-validar.md).
- [ ] Verificar que los plugins de la app (descubrimiento mDNS, lector QR) funcionen sin internet. Algunos lectores descargan su modelo la primera vez.
- [ ] Firmware: el nodo en modo infraestructura conectado como gateway debe entregar su posición GNSS al servidor (D76, para la opción del PM); como repetidor, confirmar si la emite (D46, SW-UI-05). Pasarlo al chat de firmware.
- [x] Choque de D32 con SIS-UI-05 y SW-ASG-02, resuelto por el autor el 30-11: SIS-UI-05 se amplía al cuartel o el incidente; SW-ASG-02 se mantiene y se agrega SW-ASG-05.
- [ ] Las preguntas para la reunión con el GTO están en informacion-por-validar.md.

* [ ] Presupuesto: con la Rev C fuera (D23), el saldo pasa a +217.155 CLP; con los nodos de carga y sus baterías (D26) queda en +20.146 CLP al 29-11-2026, antes de lo por cotizar (planilla, revisión 13), pero la Etapa 2 (2.047.960) aún supera el fondo universidad en \~48.000; el QM33120WDK1 y los instrumentos de RF son lo más caro.
* [ ] Confirmar si el laboratorio de la universidad tiene analizador de espectro, VNA y medidor de consumo (SIS-REG-01, G1, ficha A.3). El tinySA y el PPK2 se usan en V1 pero están en la Etapa 2; decisión del autor del 29-11: consultar al laboratorio antes de mover el presupuesto.
* [x] Rev C (PCB propia): trabajo futuro (D23, 29-11-2026).

- [x] ~~Aprobar el protocolo de nodo no identificado (D47; protocolo-nodo-no-identificado.md): pasos del CI, sección "No identificados", marca de "ajeno" y texto de un requisito nuevo~~: aprobado el 01-12 (D77, SW-ASG-06).
- [ ] Validar con el CI (GTO) N\_mín\_cuadrilla = 5 (D74) y si cada compañía con LoRa Beacon tendría su propia clave de canal (D77). Preguntas en informacion-por-validar.md.
- [x] ~~Corregir B2: la temperatura no está en DeviceMetrics, que solo trae battery\_level, voltage, channel\_utilization, air\_util\_tx y uptime\_seconds; está en EnvironmentMetrics (verificado en los protobuf de la librería meshtastic 2.7.11). El transporte de la temperatura interna (EnvironmentMetrics, latido propio o solo la alerta térmica) lo propone el chat de firmware (handoff-firmware.md, sección 9); afecta a SW-ENE-01 y SIS-CON-06~~: verificado también en el telemetry.proto de la 2.7.26; la temperatura va en el latido (D61), B2 y SW-ENE-01 corregidos.
- [x] ~~Definir con el chat de firmware el .proto de los mensajes propios (D51)~~: formato 1 en proto/lorabeacon.proto (D62).
- [x] ~~Entregar al servidor los vectores de prueba del formato 1 (handoff-firmware.md, sección 11; bloque E3 del chat de firmware)~~: 20 vectores en proto/vectores/formato1.json, generados y verificados con proto/vectores/generar.py (01-12). El comportamiento ante un payload truncado o vacío queda por decidir en P8.
- [x] ~~Aprobar el plan de implementación del firmware (docs/plan-firmware.md): dónde vive el código, compilación, contrato del .proto, configuración versionada y compilación de pruebas (propuestas P-F1 a P-F5)~~: aprobado el 01-12 (D69–D73).
- [ ] EIRP por modo (SIS-REG-01, D1, D11): en el RAK4631 el driver ya limita el SX1262 a 22 dBm (SX126xInterface.cpp, 2.7.26; verificado), así que el 1 W de ANZ no sale al aire; el riesgo es la antena. Con 22 dBm, una antena de más de 5 dBi (menos la pérdida del cable) supera 27 dBm EIRP, como la del repetidor de D11. La potencia de cada modo en config/nodos/ debe salir de la ganancia de su antena, y el script de configuración debe rechazar una combinación que pase de 27 dBm; el límite del firmware (D72) no basta. Se mide en B-11.
- [ ] Repetidor: fijar rebroadcast\_mode = ALL en un segundo paso, después de elegir el rol ROUTER (en la 2.7.26 ese rol lo deja en CORE\_PORTNUMS\_ONLY y no retransmite el puerto privado), dejarlo en la configuración versionada (SIS-MNT-02) y probar en banco que el repetidor retransmite el latido y la difusión del mayday. Evaluar LOCAL\_ONLY en el mismo banco.
- [ ] Fuente del mayday\_id: HardwareRNG::fill directo, sorteando otra vez si sale 0 (propuesta del chat de firmware, bloque B).
- [x] ~~Subir el traspaso de firmware a la v0.4~~: hecho el 01-12 (D60–D62, 3 envíos, D67 y la pregunta del sensor de temperatura).
- [ ] Verificar que el sensor interno de temperatura del nRF52840 (D61) cumple CAP-TEMP (resolución ≤ 1 °C hasta al menos 80 °C) y representa la temperatura que protege U\_term: mide el chip, no el aire dentro de la carcasa. Rango, resolución, precisión y desfase chip–carcasa, a medir en T5.3 (traspaso de firmware, pregunta 13). PV.
- [ ] Confirmar el detalle de D52: si el wearable se reinicia con una cancelación aún sin confirmar, sigue repitiendo la cancelación (propuesta).
- [ ] Confirmar si Meshtastic 2.7.26 informa battery\_level = 101 con alimentación externa (SIS-ENE-03).
- [x] ~~Definir con el firmware la hora del fix de la "última posición conocida" del mayday y de la cancelación (B2, D51)~~: campo ts\_fix de la posición, 0 = sin hora (D62).
- [x] ~~Asegurar que la temperatura interna llegue de forma periódica y no solo con la alerta térmica~~: llega en cada latido, cada T\_latido (D61).
- [x] ~~Confirmar si, al volver a desplegar una cuadrilla replegada, su tiempo desplegado parte de cero o se acumula (D56)~~: parte de cero y cada despliegue queda registrado (D58).
- [x] ~~Si se cierra el incidente con una cuadrilla desplegada, cerrar su despliegue a la hora del cierre (propuesta; D58)~~: el sistema avisa con hora de despliegue, integrantes, tarea y zona aproximada, y con la confirmación del operador registra el repliegue a la hora del cierre (D59).
- [ ] Seguimiento por cuadrilla en incidentes masivos: si hay riesgo de saturar el canal de RF, el sistema pasaría de seguir a cada bombero a seguir cada cuadrilla, con uno o dos wearables por cuadrilla (cabeza y cola). Falta decidir la versión, los requisitos y el criterio para elegir el modo; la contabilidad por cuadrilla (D56, D58) ya no depende de que cada bombero tenga un wearable.

### H.2 Pendientes externos

- [ ] Comité de ética de la universidad.
- [ ] Autorización de la comandancia.
- [ ] Respuesta de MSA y del fabricante del chaquetón sobre el montaje.
- [ ] Permiso experimental de SUBTEL para UWB fuera del laboratorio.
- [ ] Asignación de profesor guía.

### H.3 Registro de cambios

| Fecha | Versión | Cambio |
| --- | --- | --- |
| 27-11-2026 | 0.1 | Primera versión: estructura ISO/IEC/IEEE 29148, requisitos de V1 a V3, contratos de interfaz, fichas WisBlock y decisiones D9–D16 |
| 28-11-2026 | 0.2 | Consolidación con el presupuesto (revisión 8 de la planilla): CAP-UWB y HW-RIT-01 con PDoA solo en el receptor, ficha A.2, etapas de hardware, decisiones D17 y D18, referencias y pendientes |
| 28-11-2026 | 0.2 | D18 aprobada: revisiones A (kit WisBlock, LiPo), B (base propia, LiFePO4) y C (PCB con los chips de WisBlock); ficha A.2 con L76K, LIS3DH, LPS22HB y energía BQ25170 + buck-boost + MAX17260 |
| 29-11-2026 | 0.2 | D19 (MediumFast fijo) y D20 (SIS-AMB-02 y SIS-SEG-03 pasan a V2); HW-AMB-01 y Anexo C ajustados; SW-CON-04 fuera del Anexo D; totales: 104 vigentes, 85 V1, 11 V2, 8 V3; pendiente de instrumentos con PPK2 |
| 29-11-2026 | 0.2 | D21 (firmware 2.7.26), D22 (H1 con 6 reales y carga simulada) y D23 (Rev C a trabajo futuro); tabla 6.3 y H.1 ajustadas; Anexo G con la Ley 21.855 (vigencia de la Ley 21.719 al 15-10-2027) |
| 29-11-2026 | 0.2 | T\_rastro aprobado por el autor: 30 min por defecto, con opciones de 30 min, 1 h, 3 h o todo; solo limita el recorrido dibujado |
| 29-11-2026 | 0.2 | H.1: "condiciones actuales" = terreno y clima (nuevo pendiente sobre su fuente sin internet); ancla de acceso en revisión por ser falible; montaje forestal y formato SCI a la reunión con el GTO; huecos de A.1, rol del gateway y selector a un chat aparte |
| 29-11-2026 | 0.2 | Resolución de 10 conflictos con los documentos de contexto: decisiones D24 a D29; ficha A.2 (Rev B) nueva y Anexo A renumerado (A.3 Rev C, A.4 modos); B3 con id propio del equipo; SW-CON-02 con difusión de respaldo; SW-INT-03 y 04 nuevos (106 vigentes); HW-AMB-02 en dos etapas; última entrada pendiente; tareas en el catálogo de hitos |
| 30-11-2026 | 0.2 | D31–D35 (chat de UI) y D36 (UTM) traducidas: parámetros T\_cancel y T\_bloqueo; nuevos SIS-UI-06, SIS-CON-10 y 11, SIS-UBI-07, SW-CON-05, SW-UI-07 a 11 (116 vigentes, 97 de V1); SW-UI-04 con grilla UTM; mensaje de cancelación en B2; campos de cancelación y cierre en la tabla alarma (B3); LCES y modo evacuación fuera de V1; pendientes en H.1. En espera: choque de D32 con SIS-UI-05 y SW-ASG-02 |
| 30-11-2026 | 0.2 | Choques de D32 resueltos por el autor: SIS-UI-05 se amplía a "en el cuartel o en el incidente"; SW-ASG-02 se mantiene y se agrega SW-ASG-05 (nodo sin enlazar se enlaza en la vista operativa con cuadrilla nueva). 117 vigentes, 98 de V1 |
| 30-11-2026 | 0.2 | D37 (selector de 2 posiciones; gateway o repetidor según la conexión USB de datos): HW-INT-01, SW-INT-01, CAP-MODO y definición de modo. D38 (ancla a brainstorming): H2 retirada; SIS-UBI-04, HW-UBI-03 y 04 retirados; SIS-UBI-08 nuevo (registro manual de entrada y salida); SIS-CON-02, SIS-UI-05, B1, B2, B3, A.4, Anexos D y E, 8.2 y H.1 ajustados. 115 vigentes: 98 de V1, 9 de V2 y 8 de V3 |
| 30-11-2026 | 0.2 | D39 (stack del prototipo: FastAPI, SQLite con aiosqlite, Svelte 5 + Vite, MapLibre + PMTiles, SSE + REST; precisa D6). B4 con la implementación. H.1: service worker o HTTPS local, y tolerancia de "sin reporte" |
| 30-11-2026 | 0.2 | D40 (app Android con Capacitor para la tablet, localhost para la laptop, descubrimiento por mDNS con QR de respaldo, sin certificados ni dominio; precisa D39). SW-UI-01 reescrito. SIS-INT-04 nuevo: aviso de pérdida del enlace interfaz–servidor (116 vigentes: 58 del sistema; 99 de V1). Anexo D ajustado (NEC-01, NEC-10). H.1: interfaz y HTTPS resuelto; nuevos pendientes de router del PM y plugins sin internet |
| 30-11-2026 | 0.2 | D41: Anexo B3 completo (claves en evento y alarma; nombre, T\_zona y T\_rastro en incidente; tipos de evento según B2; asignación abierta única por dispositivo; nodo\_historial y bitacora). Sin cambios en los requisitos. Coherencia: estado de D5 (reemplazada por D38), D6 (precisada por D39) y D10 (precisada por D37); SIS-UI-05 dice "sin app de teléfono"; fila de D37 y D38 en Revisiones; rutas de documentos sin carpeta |
| 30-11-2026 | 0.2 | D42 (tolerancia de "sin reporte": K\_latido y T\_gracia nuevos en la tabla 4.1; SIS-CON-01 reescrito; R1 ajustado en el Anexo E), D43 (prioridad del estado mostrado), D44 (maydays apilados), D45 (chip "Activar sonido" en la laptop) y D46 (posición del PM y de los repetidores por GNSS o a mano). H.1: tolerancia resuelta, pendiente del beep precisado y pendiente nuevo de GNSS en modo infraestructura. Sin cambios en el conteo de requisitos |
| 01-12-2026 | 0.2 | D47 (nodo no identificado: se guarda y se alerta; el CI lo identifica), D48 (mayday sin incidente abierto), D49 (sin cierre del incidente con maydays sin cerrar), D50 (id aleatorio de 32 bits por mayday y cuatro reglas), D51 (contrato de los mensajes propios: .proto con versión, posición en la cancelación, mayday activo en el latido, hora 0 = sin hora) y D52 (mayday que sobrevive a un reinicio). B2 y B3 ajustados; H.1 con cinco pendientes nuevos, entre ellos el error de B2 sobre la temperatura. Sin cambios en el conteo de requisitos. Primer cambio hecho en la copia del repositorio; pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D53 (alerta térmica como condición: termina con una lectura posterior que no supera U\_term), D54 (wearable asignado sin ningún paquete: SIN REPORTE desde el primer momento) y D55 (un latido "inmóvil" inicia la inmovilidad como respaldo). SIS-CON-01 y SIS-CON-06 precisados; B2 (latido) ajustado; H.1 con dos pendientes nuevos (hora del fix de la última posición del mayday y temperatura periódica). Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D56 (despliegue y repliegue por cuadrilla, que marca el CI, fijan el tiempo desplegado y la alerta de T\_zona) y D57 (orden de las cuadrillas que fija el CI). SIS-CON-05 y SW-UI-06 precisados; B3 con la columna orden en cuadrilla y la tabla despliegue (13 tablas; migración en P3); B4 con desplegar, replegar y ordenar; H.1 con un pendiente nuevo (¿el tiempo parte de cero al volver a desplegar?). Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D58 (cada despliegue de una cuadrilla parte de cero; registro de despliegues con cuadrilla, integrantes, salida, regreso y tiempo total, exportado en CSV). SIS-CON-05 y SW-DAT-03 precisados; B3 (despliegue con id e integrantes desde miembro\_cuadrilla, sin tabla nueva) y B4 (exportación) ajustados; H.1: resuelto si el tiempo parte de cero; nuevos el despliegue abierto al cerrar el incidente y el seguimiento por cuadrilla en incidentes masivos. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D59 (cuadrillas desplegadas al cerrar el incidente: aviso con hora de despliegue, integrantes, tarea y zona aproximada; con la confirmación, se registran replegadas a la hora del cierre; igual al disolver una cuadrilla desplegada). B4 precisado; H.1: resuelto el despliegue abierto al cierre. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D60 (puerto privado 300), D61 (temperatura interna en el latido) y D62 (formato 1 de los mensajes propios, proto/lorabeacon.proto). Correcciones verificadas en el firmware 2.7.26: B2 (temperatura fuera de DeviceMetrics; 3 envíos con want\_ack, no 5; tamaños y tiempos en aire recalculados con la fórmula de Semtech) y A.4 (el rol ROUTER deja rebroadcast\_mode en CORE\_PORTNUMS\_ONLY: el repetidor necesita ALL). SW-ENE-01 reescrito; B2 ajustado (telemetría, latido, mayday, inmovilidad y nota); H.1: cinco pendientes resueltos y cuatro nuevos. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D63 (desenlazar: motivo obligatorio, sale de la lista y de su cuadrilla, aviso y confirmación si está desplegado o sin reporte, rechazo con un mayday sin cerrar; cambio de equipo que conserva cuadrilla, líder y tiempo desplegado; último usuario en la alarma de un equipo desenlazado). B4 con la fila Enlaces. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D64 (llegada por bombero), D65 (orden de los banners de mayday), D66 (contadores de la barra), D67 (antigüedad de la posición del mayday por desfase medido) y D68 (precisiones de D63). SIS-CON-04 ajustado. H.1: pendiente nuevo del sensor de temperatura del nRF52840; resuelto el traspaso de firmware v0.4. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D69 (fork de meshtastic/firmware como submódulo firmware/, rama lb/2.7.26), D70 (PlatformIO, entorno rak4631\_lorabeacon, pruebas nativas en Docker o en la integración continua del fork), D71 (proto/ como fuente única del contrato; el fork verifica su copia contra los vectores), D72 (configuración versionada en config/nodos/ con scripts/configurar\_nodo.py; región, preset y nombre del canal al compilar, sin la clave; límite de 22 dBm) y D73 (compilación de pruebas LB\_PRUEBAS). H.1: resuelto el plan de firmware; nuevo el EIRP por modo. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 01-12-2026 | 0.2 | D74 (N\_mín\_cuadrilla = 5, PV), D75 (el bombero en mayday suma a "en alerta"; los contadores no filtran; precisa D66), D76 (PM marcado a mano, con la opción del GNSS del gateway; cambia D46 para el PM), D77 (protocolo de nodo no identificado aprobado), D78 (la lista no cambia de alto; avisos y acciones en la columna del mapa; modal usable con guantes) D79 (alta de equipos desde config/nodos/inventario.csv; gateway virtual por TCP; P8 en P8a y P8b) y D80 (cuadrilla bajo el mínimo: aviso sin bloqueo). Tabla 4.1 con N\_mín\_cuadrilla; SW-ASG-05 ajustado; SW-ASG-06 nuevo (117 vigentes: 58 del sistema; 100 de V1); Anexo D (NEC-04). H.1: protocolo aprobado; posición GNSS del gateway como requisito para el firmware; validación nueva con el GTO. Pendiente de conciliar con la ERS viva |
| 02-12-2026 | 0.2 | D81 (acciones de cuadrilla en una tarjeta de la columna del mapa; el encabezado conserva 32 px), D82 (nodo sin enlazar: "Enlazar y armar" o "Enlazar y desplegar", con al menos un compañero), D83 (marca "ajeno" hasta deshacerla, guardada en la bitácora; B3 sin cambios) y D84 ("Disolver cuadrilla" en B4, con el aviso de D59 si está desplegada). B4 con la fila Nodos no identificados. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 02-12-2026 | 0.2 | D85 (mapa offline de la zona: OpenStreetMap del build de Protomaps y relieve de Mapterhorn, Copernicus GLO-30 en Chile, en PMTiles por zona generados antes del incidente; curvas de nivel y sombreado generados en la interfaz; sin mapa, la grilla UTM). B4: filas Mapas offline y Recorridos. H.1: terreno resuelto, falta el clima. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 02-12-2026 | 0.2 | D86 (PM automático con el GNSS del gateway, corregible con un solo diálogo al tocar su ícono; la posición corregida manda y se puede volver a la del gateway; precisa D76). Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 02-12-2026 | 0.2 | D87 (capa satelital opcional de la zona: Sentinel-2 L2A en color verdadero, 10 m, en PMTiles generado antes del incidente; vista "Mapa / Satélite" atenuada bajo caminos, curvas, nombres y marcadores; precisa D85). B4: fila Mapas offline con la capa satelital. Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
| 03-12-2026 | 0.2 | D88 (PM sin GNSS del gateway: acción "+ Marcar PM" manual y retorno al GNSS cuando llegue; precisa D86 y SW-UI-05) y D89 (operación en 1 o 2 pantallas y paneles 1 / 2 / 3 sincronizados por SSE, con `--lan`, barra lateral colapsable en Panel 2, drag & drop + botones ≥ 44–48 px con confirmación en cuadrilla desplegada/líder, tarjetas en rojo en mayday, selector en barra de 56 px, auto-expansión de Panel 1 con fallback al modo default y audio solo en Pantalla 1). Cierre de P7: SIS-CON-04, SIS-DAT-02, SW-UI-03, SW-DAT-03, SW-DAT-04 y SW-UI-11 marcados Implementado (SCI en formato provisorio hasta T0.7). Sin cambios en el conteo de requisitos. Pendiente de conciliar con la ERS viva |
