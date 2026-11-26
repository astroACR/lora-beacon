export type Conf = 'v' | 'i' | 'e' | 'p'
export const CONF: Record<Conf, string> = { v: 'Verificado', i: 'Inferencia', e: 'Evidencia limitada', p: 'Por verificar' }

export const FIGS = [
  ['20', 'bomberos por incidente (compañía de ~70)'],
  ['12 meses', 'hasta la presentación del título'],
  ['4', 'hipótesis medibles (H1–H4) + evaluación UX'],
  ['~43 s', 'intervalo mínimo por bombero en MediumFast'],
]

export const CORRECCIONES: [string, Conf][] = [
  ['Meshtastic no usa LoRaWAN: es una malla propia sobre LoRa.', 'v'],
  ['El GPS no localiza a nadie dentro de una estructura.', 'v'],
  ['Un radar no rastrea beacons; detecta personas. Para el RIT se usa UWB.', 'v'],
  ['El intervalo X no es libre: lo limita el tiempo en aire del canal.', 'i'],
  ['Casco descartado: MSA no permite fijar accesorios no autorizados.', 'v'],
]

export const CAPAS = [
  { k: 'A', t: 'Contabilidad', q: '¿Quién opera, desde cuándo, está vivo y en movimiento, pidió mayday?', c: 'border-t-primary',
    d: [['Forestal', 'Latido + mayday + inmovilidad por LoRa'], ['Estructural', 'Igual, más entrada y salida automática en el ancla de acceso']] },
  { k: 'B', t: 'Ubicación gruesa', q: '¿Dónde aproximadamente?', c: 'border-t-char',
    d: [['Forestal', 'GNSS'], ['Estructural', 'Última posición GNSS + acceso de entrada + piso por barómetro diferencial (H4)']] },
  { k: 'C', t: 'Búsqueda RIT', q: '¿Hacia dónde camino y a cuántos metros está?', c: 'border-t-amb',
    d: [['Lejos', 'Intensidad LoRa + capa B (como el Bluetooth del AirTag)'], ['Cerca', 'UWB: distancia TWR + ángulo PDoA']] },
]

export const REQ: [string, string][] = [
  ['R1', 'CUANDO un wearable asignado pase T_latido sin enviar estado, EL SISTEMA DEBE marcarlo SIN REPORTE en la interfaz dentro de 5 s.'],
  ['R2', 'CUANDO un bombero presione el botón de mayday, EL SISTEMA DEBE mostrar una alarma prioritaria con nombre, última posición y última entrada en menos de 10 s de extremo a extremo.'],
  ['R3', 'CUANDO el acelerómetro no detecte movimiento durante T_inmóvil (30 s), EL WEARABLE DEBE enviar una alerta de inmovilidad.'],
  ['R4', 'CUANDO un wearable cruce el ancla de acceso, EL SISTEMA DEBE registrar entrada o salida, hora y ancla, y actualizar el conteo de personal en zona de peligro.'],
  ['R5', 'CUANDO el wearable se mueva más de 30 m desde el último reporte, EL WEARABLE DEBE enviar su posición respetando T_mín; SI está quieto, cada T_reposo.'],
  ['R6', 'CUANDO se active un mayday o el RIT lo solicite, EL WEARABLE DEBE habilitar el respondedor UWB en modo búsqueda.'],
  ['R7', 'CUANDO el receptor RIT esté a menos de R_uwb, EL RECEPTOR DEBE mostrar la distancia (0,1 m) y una flecha, y emitir un tono proporcional a la distancia.'],
  ['R8', 'CUANDO la temperatura interna supere 60 °C, EL SISTEMA DEBE mostrar una alerta térmica de ese bombero.'],
  ['R9', 'CUANDO la batería baje del 20 %, EL SISTEMA DEBE avisar en la interfaz antes del despliegue.'],
  ['R10', 'EL SISTEMA DEBE funcionar sin internet ni red celular.'],
  ['R11', 'EL SISTEMA DEBE cifrar todo el tráfico en un canal privado; nunca el canal por defecto de Meshtastic.'],
  ['R12', 'CUANDO se cierre un incidente, EL SISTEMA DEBE exportar el registro y aplicar la política de retención.'],
  ['R13', 'LA INTERFAZ DEBE mostrar a los 20 bomberos en una pantalla de tablet sin desplazamiento, con alarmas visibles a 1 m.'],
  ['R14', 'EL WEARABLE DEBE operar de forma autónoma, sin emparejarse a teléfono, radio ni otro equipo.'],
  ['R15', 'EL WEARABLE DEBE informar su estado sin pantalla: LED y vibración o tono para enlace OK, batería baja y mayday enviado.'],
  ['R16', 'CUANDO se asigne un wearable en el cuartel, EL SISTEMA DEBE permitirlo desde el gateway o la tablet (acercándolo al ancla o con un código), sin app ni cables.'],
]

export const LIM_TEC: [string, Conf][] = [
  ['Meshtastic no garantiza entrega de extremo a extremo; la confirmación es solo entre vecinos.', 'v'],
  ['LoRa pierde ~10 dB por losa; desde subterráneos mucho más.', 'e'],
  ['El ángulo UWB es sensible a la orientación de las placas.', 'e'],
  ['Las radios probadas por NIST fallaron a 160 °C en menos de 15 min (Clase II); bajo el traje resistieron más.', 'v'],
  ['LiFePO4 opera hasta ~60 °C; el descontrol térmico puede empezar entre 70 y 110 °C.', 'v'],
  ['ULTEM 9085: HDT ~153 °C, uso continuo hasta 170 °C. No basta sola para la Clase II.', 'v'],
]

export const REG: [string, string, Conf][] = [
  ['LoRa 915–928 MHz', '≤ 500 mW radiados con espectro ensanchado (j.3); 1 W en 913–919 y 925–928 (j.4). Meshtastic asigna ANZ a Chile, que trae 1 W por defecto: fijar ≤ 27 dBm EIRP', 'v'],
  ['UWB portátil', 'De mano, interior o exterior, antenas en la unidad, 3,1–10,6 GHz a −41,3 dBm/MHz', 'v'],
  ['UWB interior', 'Restringido a recintos cerrados', 'v'],
  ['Wearable y ancla', 'No calzan limpio en "de mano" ni en "interior"', 'i'],
  ['Certificación', 'Obligatoria para comercializar o ceder; ¿prestar prototipos cuenta?', 'p'],
  ['Permiso experimental', 'Permiso de Servicios Limitados Experimentales; hasta 60 días hábiles (dato del usuario)', 'p'],
  ['Datos personales', 'Ley 21.719 con vigencia al 1-12-2026; postergación en trámite', 'p'],
]

export const DEC: [string, string, string, string, Conf][] = [
  ['D1 Radio de largo alcance', 'Meshtastic sobre LoRa 915–928 MHz, región ANZ, ≤ 27 dBm EIRP', 'LoRaWAN con gateway; MeshCore', 'Sin infraestructura, malla en quebradas, hardware barato, integración ATAK', 'v'],
  ['D2 Preset e intervalo', 'MediumFast al inicio; ShortFast con repetidores. Intervalo adaptativo por T_mín', 'LongFast (satura con 20 nodos)', 'El canal manda sobre el alcance', 'i'],
  ['D3 Hardware por etapas', 'T1000-E comercial en Fases 1–2 (configurado por CLI); PCB propia en Fase 5', 'PCB desde el inicio', 'Validar la capa A sin quedar bloqueado por hardware', 'i'],
  ['D4 RIT', 'UWB: distancia TWR + ángulo PDoA (kits Qorvo), activado por mayday', 'Bluetooth Channel Sounding; intensidad RSSI', 'Mejor puntaje en la matriz; mismo principio que el AirTag', 'v'],
  ['D5 Contabilidad estructural', 'Ancla de acceso: escaneo BLE + compuerta UWB < 2 m', 'Registro manual en tablet', 'Automatiza el procedimiento de contabilidad del SCI', 'i'],
  ['D6 Software', 'Python + meshtastic + SQLite + PWA local; ATAK opcional', 'Solo ATAK; nube', 'Dominio del lenguaje, sin internet, UX propia', 'i'],
  ['D7 Ubicación y carcasa', 'Pechera o arnés del ERA sin modificar EPP; ULTEM 9085 + aislación', 'Casco (MSA lo prohíbe); PEEK', 'La protección bajo el traje es la mitigación principal', 'v'],
  ['D8 Ensayos térmicos', 'Horno de la universidad como ensayo principal; casa de humo como validación', 'Solo casa de humo', 'Repetible (Clases I y II de NIST) antes del fuego real', 'i'],
]

export const PRESETS: [string, number][] = [['LongFast', 0.641], ['MediumFast', 0.181], ['ShortFast', 0.053], ['ShortTurbo', 0.026]]

export const MODELO: [string, string][] = [
  ['bombero', 'id PK, nombre, rol, activo'],
  ['dispositivo', 'node_id PK, tipo (wearable, ancla, rit, repetidor), hw_version'],
  ['incidente', 'id PK, tipo (forestal, estructural, entrenamiento), inicio, fin, modo_sombra'],
  ['asignacion', 'incidente_id, bombero_id, node_id, desde, hasta; UNIQUE(incidente_id, node_id)'],
  ['evento', 'tipo (pos, latido, mayday, inmovil, acceso, termica, bateria), ts_rx, ts_tx, lat, lon, alt_m, presion_hpa, temp_c, bat_pct, rssi, snr, hops, extra JSON'],
  ['acceso', 'node_id, ancla_id, sentido (entrada, salida), ts'],
  ['alarma', 'tipo, ts_inicio, ts_ack, ack_por (mide el tiempo hasta el reconocimiento)'],
]

export const MESES = ['Dic', 'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov']
export type Kind = 'n' | 'x' | 'f'
export const GANTT: [string, string, number, number, Kind][] = [
  ['Fase 0 Formalización', 'ética, SUBTEL, entrevistas', 1, 3, 'f'],
  ['Fase 1 Banco y software', 'T1000-E, gateway, interfaz', 1, 3, 'n'],
  ['Fase 2 Validación forestal', 'H1 con el GTO', 3, 5, 'n'],
  ['Fase 3 Estructural', 'ancla, barómetro, LoRa interior', 4, 7, 'n'],
  ['Fase 4 RIT UWB', 'kits Qorvo, prueba A/B (H3)', 6, 9, 'x'],
  ['Fase 5 PCB y térmica', 'horno, casa de humo, batería', 7, 10, 'x'],
  ['Fase 6 Modo sombra y UX', 'incidentes reales, SUS', 9, 11, 'x'],
  ['Fase 7 Cierre', 'análisis y redacción', 11, 12, 'f'],
]

export const TAREAS: [string, string, [string, string][]][] = [
  ['Fase 0: Formalización', 'meses 1–3', [
    ['0.1 Profesor guía y anteproyecto', 'Problema, H1–H4, alcance y no alcance. Acepta: anteproyecto aprobado.'],
    ['0.2 Ética y autorizaciones', 'Comité de ética, consentimiento informado, política de datos, presentación a la comandancia. Acepta: autorización escrita.'],
    ['0.3 Fabricantes de EPP', 'Consulta a MSA y al fabricante del chaquetón sobre fijar el accesorio. Acepta: respuesta archivada.'],
    ['0.4 Presupuesto y fondos', 'Cotizar 6 T1000-E, 2 kits UWB, filamento y PCB; postular a fondo de la universidad. Acepta: planilla y postulación.'],
    ['0.5 Trámite SUBTEL', 'Permiso de Servicios Limitados Experimentales + consulta escrita (wearable no de mano, ancla fija, prestar prototipos). Acepta: respuesta antes de la Fase 2.'],
    ['0.6 Entrevistas de requisitos', '2–3 instructores RIT habilitados por la ANB y 2–3 CI, con consentimiento. Acepta: tabla de requisitos trazable.'],
  ]],
  ['Fase 1: Banco y software', 'meses 1–3', [
    ['1.1 Configurar nodos', 'Región ANZ, ≤ 27 dBm EIRP, PSK propio, rol TRACKER, MediumFast, smart broadcast. Acepta: 6 nodos se ven y ninguno usa el canal por defecto.'],
    ['1.2 Gateway', 'gateway/ingest.py por serial a la tabla evento (esquema en db/schema.sql). Acepta: 100 paquetes con RSSI y SNR.'],
    ['1.3 Motor de estados', 'gateway/estado.py para R1, R2, R3 y R9. Acepta: test_estado.py con eventos simulados pasa.'],
    ['1.4 Interfaz del CI', 'PWA en web/: tarjetas, contador, alarmas con reconocimiento de un toque (R13). Acepta: 20 nodos simulados sin desplazamiento en la tablet.'],
    ['1.5 Banco de capacidad', 'Uso del canal real vs fórmula de T_mín. Acepta: informe de error predicho vs medido.'],
    ['1.6 Interfaz física del wearable', 'Mayday manteniendo 2 s, LED y vibración o tono, asignación sin app (R15, R16). Acepta: 5 bomberos con guantes lo usan sin instrucciones.'],
  ]],
  ['Fase 2: Validación forestal', 'meses 3–5', [
    ['2.1 Mapa de cobertura', 'MediumFast vs ShortFast con 0, 1 y 2 repetidores en quebrada. Acepta: mapa de entrega por punto.'],
    ['2.2 Ejercicio H1', 'Ejercicio con el GTO, hasta 20 nodos. Acepta: entrega y antigüedad con intervalos de confianza.'],
  ]],
  ['Fase 3: Estructural', 'meses 4–7', [
    ['3.1 LoRa en interior', 'RSSI, SNR y entrega desde cada piso del cuartel y desde la casa de humo. Acepta: tabla de pérdida por losa.'],
    ['3.2 Ancla de acceso', 'nRF52840 + DWM3001C + barómetro (R4). Acepta: 50 cruces con ≥ 99 % correctos.'],
    ['3.3 Piso por barómetro (H4)', 'Estimación en el cuartel de 3 pisos. Acepta: tasa de acierto reportada.'],
    ['3.4 Caracterización térmica de la casa de humo', 'Termocuplas tipo K + datalogger a la altura del pecho, 3 o más ejercicios. Acepta: curvas asociadas a Clases I y II.'],
  ]],
  ['Fase 4: RIT con UWB', 'meses 6–9', [
    ['4.1 Medición con kits Qorvo', 'Distancia y ángulo con línea de vista, 1 y 2 muros, varias orientaciones. Acepta: errores por condición y R_uwb real.'],
    ['4.2 Receptor RIT', 'Firmware y pantalla en rit/: flecha, distancia y tono (R7). Acepta: guía a un beacon oculto a 15 m.'],
    ['4.3 Prueba A/B (H3)', 'Equipos RIT con y sin receptor, orden aleatorio, casa de humo. Acepta: tiempos con prueba estadística.'],
  ]],
  ['Fase 5: PCB y térmica', 'meses 7–10', [
    ['5.1 Esquemático y PCB', 'KiCad: nRF52840 + SX1262 + GNSS + DWM3001C + barómetro + IMU + temperatura; variante de firmware Meshtastic. Acepta: 3 placas pasan las pruebas de la Fase 1.'],
    ['5.2 Carcasa', 'ULTEM 9085 + aislación, montaje en arnés sin modificar EPP. Acepta: sellado probado con chorro de agua y montaje aprobado por la compañía.'],
    ['5.3 Ensayo térmico en horno', 'Muestra de chaquetón, termocuplas, Clase I (100 °C, 25 min) y luego Clase II (160 °C, 15 min), transmitiendo; 3 repeticiones. Acepta: curvas y funcionamiento continuo.'],
    ['5.3b Validación en casa de humo', 'Solo configuraciones que pasaron el horno: sin módulo, módulo sin portador, módulo puesto; corte si > 60 °C internos. Acepta: datos coherentes con el horno.'],
    ['5.4 Batería', 'Autonomía ≥ 12 h con el perfil real. Acepta: consumo medido y autonomía calculada.'],
  ]],
  ['Fase 6: Modo sombra y UX', 'meses 9–11', [
    ['6.1 Incidentes reales en modo sombra', 'Registro automático, observador designado, nadie decide con el sistema. Acepta: N incidentes sin interferencia operativa.'],
    ['6.2 Evaluación de UX', '5 o más CI o capitanes, SUS y NASA-TLX en escenario simulado. Acepta: puntajes y cambios aplicados.'],
  ]],
  ['Fase 7: Cierre', 'meses 11–12', [
    ['7.1 Análisis y redacción', 'H1–H4, límites y camino a producto (certificación, fondos). Acepta: tesis entregada.'],
  ]],
]

export const HIP: [string, string, string, string][] = [
  ['H1 Forestal', 'Entrega de posiciones; antigüedad de la última posición', 'Terreno de quebrada, 20 nodos', '≥ 95 %; ≤ X'],
  ['H2 Ancla', 'Coincidencia con el control manual', 'Entrenamiento estructural', '≥ 99 %'],
  ['H3 RIT', 'Tiempo de localización, con y sin receptor (A/B)', 'Casa de humo con fuego real', 'Reducción significativa'],
  ['H4 Piso', 'Acierto de piso', 'Cuartel de 3 pisos', '≥ 90 %'],
  ['R2 Mayday', 'Latencia de extremo a extremo', 'Todos', '< 10 s'],
  ['UX', 'SUS y NASA-TLX', 'Simulación con CI', 'SUS ≥ 70'],
]

// [riesgo, probabilidad 0 baja..2 alta, impacto 0 medio..2 crítico, mitigación, señal]
export const RIESGOS: [string, number, number, string, string][] = [
  ['Alcance excesivo para una persona', 2, 1, 'Núcleo (Fases 1–3) y extensiones (4–6)', 'Fase 3 atrasada más de 1 mes'],
  ['Sin autorización ética o de la comandancia', 1, 1, 'Plan sólido; pasar a solo entrenamiento', 'Rechazo o demora'],
  ['Doble rol en incidentes', 1, 1, 'Registro automático + observador', 'Distracción reportada'],
  ['SUBTEL interpreta que prestar es ceder', 1, 1, 'Consulta escrita + permiso experimental', 'Respuesta negativa'],
  ['Saturación del canal', 1, 1, 'Preset rápido, repetidores, intervalo adaptativo', 'Uso del canal > 25 %'],
  ['Ángulo UWB inestable', 1, 0, 'Distancia como dato principal, ángulo como guía', 'Saltos > 30°'],
  ['Potencia LoRa fuera de norma (ANZ trae 1 W)', 1, 0, 'Fijar potencia en la Tarea 1.1', 'Configuración sin revisar'],
  ['Falla térmica de la batería', 0, 2, 'Horno antes de fuego real, corte a 60 °C', 'Temperatura interna > 60 °C'],
]

export const PENDIENTES = [
  'Comité de ética de la universidad: en proceso.',
  'Respuesta de MSA y del fabricante del chaquetón sobre el montaje: en proceso.',
  'Respuesta de SUBTEL o permiso experimental (Tarea 0.5).',
  'Sin acceso al curso RIT de la ANB ni a NFPA 1407: se reemplazan con las guías RIC de New Jersey (consistentes con NFPA 1407) y entrevistas a instructores RIT habilitados (Tarea 0.6).',
]

export const AGENTES = [
  'Ejecuta las tareas en orden; una fase por sesión.',
  'No cambies decisiones ni alcance sin consultar al usuario.',
  'Si algo es ambiguo o está pendiente, detente y pregunta.',
  'Al terminar cada tarea, verifica su criterio, marca la casilla y anota desviaciones.',
  'Sin nube; Python estándar + meshtastic + lo mínimo para la web; nunca el canal por defecto; potencia ≤ 27 dBm EIRP.',
  'El modo sombra debe verse en la interfaz: nadie decide con el sistema durante la validación.',
]

export const REFS: [string, string][] = [
  ['ANB, malla curricular 2025–2028 (curso RIT)', 'https://anb.cl/documentos_sitio/43775_Malla_curricular_2025_2028.pdf'],
  ['Bomberos de Chile, Guía SCI, Anexo 2 (contabilidad de personal)', 'https://www.bomberos.cl/images/mini_sitio_sno/sci/descargas/Anexo%202%20-%20Procedimientos.pdf'],
  ['SUBTEL, Resolución 1985 refundida (equipos de alcance reducido)', 'https://www.subtel.gob.cl/wp-content/uploads/2019/10/Refundido_Res_1985_de_2017_2_855_2019.pdf'],
  ['Meshtastic, configuración de posición', 'https://meshtastic.org/docs/configuration/radio/position/'],
  ['Meshtastic, región LoRa por país', 'https://meshtastic.org/docs/configuration/region-by-country/'],
  ['Meshtastic, presets (blog LongFast)', 'https://meshtastic.org/blog/why-your-mesh-should-switch-from-longfast/'],
  ['Meshtastic, plugin ATAK', 'https://meshtastic.org/docs/software/integrations/integrations-atak-plugin/'],
  ['NIST TN 1850, radios a temperatura elevada', 'https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1850.pdf'],
  ['DHS, baterías para equipos de bomberos', 'https://www.dhs.gov/sites/default/files/2023-07/Batteries%20for%20Firefighting%20Equipment%20TechNote_Final_508.pdf'],
  ['Qorvo DWM3001C', 'https://www.qorvo.com/products/p/DWM3001C'],
  ['Margiani et al., AoA y distancia UWB', 'https://arxiv.org/abs/2312.13672'],
  ['DHS, sistema de proximidad UWB para RIT', 'https://www.dhs.gov/science-and-technology/news/2016/04/15/responder-news-firefighter-accountability-proximity-system'],
  ['Tiemann et al., CELIDON (UWB ad hoc)', 'https://cni.etit.tu-dortmund.de/storages/cni-etit/r/Research/Publications/2020/Tiemann_WiMob/Tiemann_WiMob_10_2020.pdf'],
  ['MSA, cumplimiento NFPA de cascos', 'https://blog.msafire.com/performance-and-nfpa-compliance-of-msa-fire-helmets/'],
  ['Stratasys, ULTEM 9085', 'https://stratasys.com/materials/search/ultem9085'],
  ['New Jersey, guías de entrenamiento RIC', 'https://www.nj.gov/dca/divisions/dfs/publications/publication/ref_booklet_12_ric_guidelines.pdf'],
  ['Fire Engineering, búsqueda con cuerda', 'https://www.fireengineering.com/firefighter-training/rope-based-search-techniques/'],
  ['Jiang et al., CHI 2004, pantallas para el CI', 'https://hci.rwth-aachen.de/materials/conferences/CHI2004/1p679.pdf'],
  ['Fire Engineering, sistemas de contabilidad (Project Mayday)', 'https://www.fireengineering.com/firefighting/the-success-of-a-good-accountability-system/'],
  ['Seeed, T1000-E', 'https://wiki.seeedstudio.com/t1000_e_intro/'],
]

export const RESUMEN = `PROYECTO: Sistema de contabilidad y localización de bomberos (tesis aplicada, individual, ~12 meses).
CONTEXTO: 1 compañía (~70 voluntarios, 20 activos). ERA MSA G1/M7 con PASS. Tablet en carro. GTO Forestal. Casa de humo con fuego real + cuartel de 3 pisos. Laboratorio con horno en la universidad.
ARQUITECTURA: wearable autónomo (sin teléfono ni radio). Capa A contabilidad (latido, mayday, inmovilidad por Meshtastic LoRa 915-928 MHz, región ANZ, ≤27 dBm EIRP + ancla de acceso BLE+UWB). Capa B ubicación gruesa (GNSS; en estructural ancla + piso por barómetro). Capa C RIT tipo AirTag (UWB TWR + PDoA, activación por mayday).
CLAVES: T_mín = N·ToA·k/U (20 nodos: ~154 s LongFast, ~43 s MediumFast, ~13 s ShortFast). Casco descartado (MSA); módulo en pechera/arnés ERA sin modificar EPP. Carcasa ULTEM 9085 (HDT ~153 °C) + aislación; horno = ensayo principal, casa de humo = validación. SUBTEL: UWB portátil OK dentro y fuera; wearable y ancla ambiguos -> permiso experimental.
HIPÓTESIS: H1 entrega forestal ≥95 %; H2 ancla ≥99 %; H3 RIT A/B; H4 piso ≥90 %; UX SUS ≥70.`
