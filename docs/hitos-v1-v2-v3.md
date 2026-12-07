# Hitos por versión (LoRa Beacon)

Versión 0.4 del reajuste, 30-11-2026 (v0.1 del 27-11; v0.2 y v0.3 del 29-11). Reemplaza el calendario de fases del plan original, que ya no está en el proyecto; las tareas conservan su número (T) y se describen en el catálogo de abajo.
Mes 1 = diciembre de 2026; mes 12 = noviembre de 2027.
Decisión del autor: V1 forestal tiene prioridad; V2 (estructural) y V3 (RIT) quedan en etapas finales, dentro de la tesis. H3 y H4 se mantienen; H2 salió de la tesis el 30-11 al pasar el ancla a brainstorming (D38).
Ante cualquier diferencia manda la ERS: https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD

## Calendario

| Fase | Versión | Meses | Tareas | Hito de salida |
|---|---|---|---|---|
| F0 Formalización | Todas | 1–3 (dic–feb) | T0.1–T0.7 | G0: autorización escrita de ética y comandancia antes de cualquier ensayo con personas |
| F1 Banco V1 | V1 | 1–4 (dic–mar) | T1.1–T1.6 con WisBlock y Meshtastic 2.7.26 (D21); T5.4 autonomía (pasa a V1) | G1: 20 nodos simulados accesibles; sin desplazamiento de página y con scroll independiente del personal si aparece Alarmas; 50 maydays < 10 s; autonomía medida ≥ 12 h |
| F2 Validación forestal | V1 | 4–6 (mar–may) | T2.1, T2.2 (6 wearables reales + 4 nodos de carga, D22 y D26) | G2: H1 medida |
| F3 Uso real y UX de V1 | V1 | 6–7 y 11–12 | T6.2 SUS y NASA-TLX con CI (meses 6–7); T6.1 modo sombra, condicionado (D24) | G3: SUS medido; incidentes sin interferencia operativa |
| F4 Estructural | V2 | 7–9 (jun–ago) | T3.1, T3.2 (registro manual), T3.3, T3.4 | G4: H4 medida; registro manual demostrado |
| F5 Búsqueda RIT | V3 | 8–10 (jul–sep) | T4.1–T4.3 (fuera del laboratorio requiere el permiso de SUBTEL) | G5: H3 medida |
| F6 Rev B y térmica | V2, transversal | 8–10 (jul–sep) | T5.1 Rev B; T5.2 carcasa por escenario (D25); T5.3 y T5.3b con la Rev B. La Rev C es trabajo futuro (D23) | G6: la Rev B pasa las pruebas de F1; curvas de Clase I y II |
| F7 Cierre | — | 11–12 (oct–nov) | T7.1 | Tesis entregada |

**Condición del modo sombra (D24, D25).** T6.1 solo se hace con una carcasa resistente, cualquiera sea la revisión. En forestal: sellado (SIS-AMB-02), Clase I y corte térmico (SIS-SEG-03), con caja comercial IP67. En estructural, además Clase II, con ULTEM 9085. Si la caja forestal pasa sus ensayos antes de F6, el modo sombra forestal puede adelantarse; si no, queda para los meses 11–12.

**Modos (D37).** Selector de 2 posiciones: nodo (wearable) e infraestructura; en infraestructura el equipo es gateway si tiene conexión USB de datos con el servidor local y repetidor si no.

**Repetidor en V1 (D29).** Va protegido, dentro del carro o bajo techo con la antena afuera; en trípode solo con buen tiempo.

**Software del CI (D39, D40, D41).** T1.2–T1.4 se construyen con el plan del prototipo (docs/plan-prototipo-ci.md, fases P0–P8): servidor FastAPI + SQLite con el modelo B3 (D41), interfaz Svelte en el navegador de la laptop (localhost) y app Android en la tablet (fase P5b). El criterio de T1.4 y G1 verifica 20 nodos simulados accesibles, sin desplazamiento de página; Alarmas y la lista de personal pueden desplazarse independientemente si no caben (D87, D88).

## Catálogo de tareas

Descripción y criterio de aceptación tomados del plan original (26-11-2026), con los ajustes posteriores entre corchetes.

| Tarea | Fase | Descripción | Acepta |
|---|---|---|---|
| T0.1 Profesor guía y anteproyecto | F0 | Problema, H1, H3, H4, alcance y no alcance [H2 retirada, D38] | Anteproyecto aprobado |
| T0.2 Ética y autorizaciones | F0 | Comité de ética, consentimiento informado, política de datos, presentación a la comandancia | Autorización escrita |
| T0.3 Fabricantes de EPP | F0 | Consulta a MSA y al fabricante del chaquetón sobre fijar el accesorio | Respuesta archivada |
| T0.4 Presupuesto y fondos | F0 | Cotizar y postular al fondo de la universidad [kits WisBlock en lugar de T1000-E; ver planilla] | Planilla y postulación |
| T0.5 Trámite SUBTEL | F0 | Permiso de Servicios Limitados Experimentales + consulta escrita (wearable no de mano, prestar prototipos) | Respuesta antes de F2 |
| T0.6 Entrevistas de requisitos | F0 | 2–3 instructores RIT habilitados por la ANB y 2–3 CI, con consentimiento | Tabla de requisitos trazable |
| T0.7 Montaje forestal (nueva) | F0 | Reunión con la operativa del GTO: montaje del wearable (opción: mochila de hidratación), formato oficial SCI 211/204 y preguntas de docs/informacion-por-validar.md | Montaje y formato acordados por escrito |
| T1.1 Configurar nodos | F1 | Región ANZ, ≤ 27 dBm EIRP, clave propia, rol TRACKER, MediumFast, smart broadcast [WisBlock, Meshtastic 2.7.26; selector de 2 posiciones, D37] | 6 nodos se ven y ninguno usa el canal por defecto |
| T1.2 Gateway | F1 | Ingesta por puerto serie a la tabla evento [identidad por id propio, D27] | 100 paquetes con RSSI y SNR |
| T1.3 Motor de estados | F1 | Estados de SIS-CON-01, 02, 03 y 07 [más cancelación y cierre del mayday, SIS-CON-10 y 11] | Prueba con eventos simulados pasa |
| T1.4 Interfaz del CI | F1 | Tarjetas, contador y alarmas con reconocimiento de un toque (SIS-UI-01) [cuadrillas, enlace previo, exportación SCI y ventana Alarmas sobre el registro (D87)] | 20 nodos simulados accesibles; sin scroll de página, con scroll independiente en Alarmas y el personal cuando no quepan (D88) |
| T1.5 Banco de capacidad | F1 | Uso del canal real frente a la fórmula de T_mín | Informe de error predicho frente a medido |
| T1.6 Interfaz física del wearable | F1 | Mayday manteniendo 2 s, LED y vibración o tono, asignación sin app (SIS-UI-03, 05) [comprobar la clave del gateway, SW-INT-03; cancelación con T_cancel y T_bloqueo, SIS-UI-06] | 5 bomberos con guantes lo usan sin instrucciones; T_cancel y T_bloqueo validados |
| T2.1 Mapa de cobertura | F2 | MediumFast frente a ShortFast con 0, 1 y 2 repetidores en quebrada (D19) | Mapa de entrega por punto |
| T2.2 Ejercicio H1 | F2 | Ejercicio con el GTO, hasta 20 nodos [6 reales + 4 nodos de carga] | Entrega y antigüedad con intervalos de confianza |
| T3.0 Rediseño del ancla | — | [Retirada el 30-11: el ancla pasó a brainstorming, D38] | — |
| T3.1 LoRa en interior | F4 | RSSI, SNR y entrega desde cada piso del cuartel y desde la casa de humo | Tabla de pérdida por losa |
| T3.2 Registro manual de entrada y salida | F4 | [Antes: prototipo del ancla. Ahora: registro manual en la tablet, SIS-UBI-08, D38] | Registro demostrado en un ejercicio estructural |
| T3.3 Piso por barómetro (H4) | F4 | Estimación en el cuartel de 3 pisos [referencia de presión en el gateway] | Tasa de acierto reportada |
| T3.4 Caracterización térmica de la casa de humo | F4 | Termocuplas tipo K + datalogger a la altura del pecho, 3 o más ejercicios | Curvas asociadas a las Clases I y II |
| T4.1 Medición con kits Qorvo | F5 | Distancia y ángulo con línea de vista, 1 y 2 muros, varias orientaciones | Errores por condición y R_uwb real |
| T4.2 Receptor RIT | F5 | Firmware y pantalla: flecha, distancia y tono (SIS-RIT-02) | Guía a un beacon oculto a 15 m |
| T4.3 Prueba A/B (H3) | F5 | Equipos RIT con y sin receptor, orden aleatorio, casa de humo | Tiempos con prueba estadística |
| T5.1 Rev B | F6 | [Base propia con módulos WisBlock, LiFePO4 y DWM3001C (ficha A.2); antes: PCB completa] | 3 placas pasan las pruebas de F1 |
| T5.2 Carcasa | F6 | [Por escenario, D25: caja IP67 en forestal; ULTEM 9085 + aislación en estructural]; montaje sin modificar el EPP | Sellado probado con chorro de agua y montaje aprobado por la compañía |
| T5.3 Ensayo térmico en horno | F6 | Muestra de chaquetón, termocuplas, Clase I (100 °C, 25 min) y luego Clase II (160 °C, 15 min), transmitiendo; 3 repeticiones | Curvas y funcionamiento continuo |
| T5.3b Validación en casa de humo | F6 | Solo configuraciones que pasaron el horno: sin módulo, módulo sin portador, módulo puesto; corte si > 60 °C internos | Datos coherentes con el horno |
| T5.4 Batería | F1 | Autonomía ≥ 12 h con el perfil real [pasa a V1] | Consumo medido y autonomía calculada |
| T6.1 Modo sombra | F3 | Registro automático, observador designado, nadie decide con el sistema [solo con carcasa resistente, D24] | N incidentes sin interferencia operativa |
| T6.2 Evaluación de UX | F3 | 5 o más CI o capitanes, SUS y NASA-TLX en escenario simulado | Puntajes y cambios aplicados |
| T7.1 Análisis y redacción | F7 | H1, H3 y H4, límites y camino a producto (certificación, fondos) | Tesis entregada |

## Ventanas que condicionan el calendario (inferencia)

- Temporada de incendios forestales: el riesgo mayor está en el verano (enero a marzo); CONAF cuenta la temporada de julio a junio. El ejercicio H1 con el GTO es controlado y no depende de la temporada. El modo sombra forestal depende además de la carcasa (D24).
- Los incendios estructurales tienden a aumentar en invierno, lo que calza con V2 en junio–agosto (por verificar con estadísticas del cuerpo).

## Riesgo de carga (meses 8–10)

V2, V3, Rev B y ensayos térmicos coinciden en los meses 8–10. Mitigado el 29-11 (D23): la Rev C pasa a trabajo futuro; y el 30-11 (D38): sin el prototipo del ancla, F4 se aliviana.
