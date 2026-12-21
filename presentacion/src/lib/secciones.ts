// Estructura de la presentación (aprobada el 02-12-2026). Público: comandante y superintendente del
// Cuerpo de Bomberos de Peñaflor. Máximo 10 minutos, con tiempo para validación y conversación.
// Separa el contenido limpio para la audiencia (titulo, bajada, puntos) de las notas del expositor
// (notas, duracion, fuentes), visibles solo al pulsar N.

export type SeccionId = 'idea' | 'dispositivo' | 'funcionamiento' | 'malla' | 'software' | 'conversacion';
export type DisposicionSeccion = 'dividida' | 'amplia' | 'completa';

export interface Seccion {
  id: SeccionId;
  /** Nombre corto: el del índice de la portada y de la barra superior. */
  nombre: string;
  /** Titular de la diapositiva. */
  titulo: string;
  /** Bajada corta opcional bajo el titular. */
  bajada?: string;
  /** Puntos breves para lectura rápida en proyección. */
  puntos: string[];
  /** Tiempo previsto, en segundos (solo visible en notas del expositor). */
  duracion: number;
  /** Guion detallado del expositor (visible con tecla N). */
  notas: string[];
  /** Documentos o decisiones de donde sale el contenido (visible con tecla N). */
  fuentes: string;
  /** Distribución visual de la diapositiva. */
  disposicion: DisposicionSeccion;
}

export const SECCIONES: Seccion[] = [
  {
    id: 'idea',
    nombre: 'La idea',
    titulo: 'Saber quién está, desde cuándo, en qué estado y con qué tarea',
    puntos: [
      'Hoy: radio y registro manual en pizarra o planilla, sin posición continua.',
      'Contabilidad automática del personal desplegado para el comandante del incidente.',
      'Complementa el SCI y el PASS; funciona 100 % sin internet.',
      'Producto primero: V1 forestal operativo; V2 estructural y V3 RIT en el roadmap v2.0.',
    ],
    duracion: 60,
    notas: [
      'Partir por el problema real en Peñaflor: hoy la cuenta se lleva por radio y registro manual en pizarra/planilla en el PM o carros; no hay posición continua ni alertas automáticas.',
      'Aclarar qué es LoRa Beacon: le entrega al CI la contabilidad automática del personal desplegado (quién está, desde cuándo, en qué estado y con qué tarea).',
      'Reforzar que complementa el SCI y el PASS (no los reemplaza) y opera sin cobertura celular ni internet.',
      'Mostrar la hoja de ruta (D97, producto primero): V1 forestal operativo de punta a punta es la prioridad; V2 estructural (piso y registro manual) y V3 búsqueda RIT quedan en el roadmap v2.0. El proyecto de título corre en paralelo y no frena las salidas con la Comandancia.',
    ],
    fuentes: 'D9 · D12 · D97',
    disposicion: 'dividida',
  },
  {
    id: 'dispositivo',
    nombre: 'El dispositivo',
    titulo: 'Un nodo autónomo que el bombero lleva puesto',
    puntos: [
      'Radio LoRa 915 MHz, GPS, acelerómetro, botón de mayday y batería Li-ion ≥ 12 h.',
      'Selector físico tapado de 2 posiciones: nodo wearable o infraestructura (repetidor / gateway).',
      'Montaje en pechera, arnés o mochila de hidratación, sin modificar el EPP.',
      'Rev A (kit WisBlock) para V1; Rev B (base propia + UWB) y Rev C en el roadmap.',
    ],
    duracion: 75,
    notas: [
      'Destacar que el bombero no necesita teléfono ni radio conectada al nodo: el wearable es autónomo. Se enciende y apaga con un interruptor tapado; el botón de mayday nunca apaga el equipo (D103).',
      'Explicar el selector de 2 posiciones (D37): el mismo hardware sirve de wearable o de infraestructura (gateway si va por USB de datos al servidor, repetidor si va solo con alimentación).',
      'Enfatizar que nunca se perfora ni modifica el EPP (casco descartado por MSA); el punto exacto en forestal se valida con el GTO.',
      'Mostrar con el cursor las partes y las pestañas Rev A (V1: celda Li-ion cilíndrica con fusible térmico, D118; carcasa impresa para ejercicios y pruebas, a incidentes reales solo en caja IP67, D108), Rev B (base propia con DWM3001C, roadmap v2.0) y Rev C (trabajo futuro).',
    ],
    fuentes: 'Anexo A de la ERS · D10 · D18 · D23 · D37 · D97 · D103 · D108 · D118 · handoff-pcb-revb.md',
    disposicion: 'dividida',
  },
  {
    id: 'funcionamiento',
    nombre: 'Cómo funciona',
    titulo: 'El nodo informa solo; el bombero no tiene que hacer nada',
    puntos: [
      'Latido automático cada 60 s con posición y batería.',
      'Sin reporte a los 135 s; alerta de inmóvil tras 150 s sin movimiento.',
      'Si el equipo se recalienta, avisa "apagado térmico" antes de cortarse.',
      'Mayday manteniendo 2 s el botón; cancelable manteniendo 5 s (solo el CI cierra).',
    ],
    duracion: 75,
    notas: [
      'Recorrer los 6 estados en el orden de la línea de tiempo (se puede hacer clic en cada paso o dejar que avance solo).',
      'Precisar tiempos según Tabla 4.1: latido T_latido = 60 s; sin reporte tras 2 latidos perdidos + 15 s de gracia = 135 s; inmóvil T_inmóvil = 150 s.',
      'Temperatura (D118, D125, D126): ya no es una alerta táctica. La batería lleva un fusible térmico; antes del corte el nodo envía "apagado térmico" y la tablet muestra un aviso ámbar (no es mayday) para controlar por radio. Está diseñado, aún no implementado: la demo en vivo todavía muestra la alerta térmica anterior.',
      'Mayday: pulsación sostenida de 2 s (T_mayday). El servidor confirma cada copia y el equipo vibra al recibir la confirmación (D99, D111; la vibración llega con el firmware FW3 y FW6). Tras 5 s de bloqueo (T_bloqueo), el bombero puede cancelar manteniendo 5 s (T_cancel) -> queda "Cancelado por bombero".',
      'Solo el comandante cierra la alarma en la tablet con "Emergencia superada" tras confirmar por radio, visual o compañero.',
    ],
    fuentes: 'Tabla 4.1 de la ERS · SIS-CON-01..11 · D28 · D31 · D42 · D50 · D99 · D111 · D118 · D125 · D126',
    disposicion: 'dividida',
  },
  {
    id: 'malla',
    nombre: 'Hasta el gateway',
    titulo: 'Repetidores y gateway llevan el mensaje hasta el puesto de mando',
    puntos: [
      'Red LoRa 915 MHz (ANZ, canal privado, sin internet): los wearables solo transmiten; repetidores y gateway llevan el mensaje.',
      'Repetidor de campo con antena en altura (5,8 dBi) para salvar quebradas.',
      'Mayday directo al gateway + difusión de respaldo; el servidor confirma y el equipo vibra.',
      'Gateway conectado por USB de datos al computador del puesto de mando.',
    ],
    duracion: 75,
    notas: [
      'Alternar los 3 modos en pantalla: (1) Solo la infraestructura retransmite, (2) Repetidor en quebrada, (3) Mayday directo + confirmación y respaldo.',
      'Por qué los wearables no retransmiten (D98): con 20 bomberos, que cada uno repita todo satura el canal. Los wearables van en CLIENT_MUTE y solo repetidores y gateway enrutan; la antena del repetidor va a 2–2,5 m del suelo o más.',
      'Explicar que en V1 el repetidor va protegido (dentro del carro o bajo techo con la antena afuera, o en trípode con buen tiempo; D29).',
      'Recalcar la doble vía del mayday (D28): mensaje directo con confirmación extremo a extremo + copia de respaldo en el canal privado con el mismo id de 32 bits (D50).',
      'Mencionar el detalle técnico mínimo: banda 915–928 MHz (región ANZ, ≤ 27 dBm EIRP en terreno), preset ShortSlow, canal privado encriptado.',
    ],
    fuentes: 'D11 · D28 · D29 · D60–D62 · D98 · D99 · D111 · D114',
    disposicion: 'amplia',
  },
  {
    id: 'software',
    nombre: 'El software',
    titulo: 'Lo que ve el comandante del incidente',
    puntos: [
      'Servidor local en el computador del PM; tablet Android (app offline con mDNS/QR) o multipantalla en red local.',
      'Apertura sin bloqueo sobre mapa offline de Peñaflor (Sector Pelvín), vista por Compañía o Cuadrilla y oficiales por clave radial.',
      'Coexistencia con o sin wearable (+N sin equipo, 1 beacon por cuadrilla o cuadrillas sin tracking RF) y exportación CSV SCI 211/204 lista.',
      'Plantilla Excel (.xlsx) adaptable a cualquier Cuerpo de Bomberos de Chile; modo sombra visible durante toda la validación.',
    ],
    duracion: 120,
    notas: [
      'Demo en vivo: si `uv run --project server lora-beacon --demo --escena penaflor` está corriendo en :8000, el iframe muestra la interfaz real con movimiento dinámico.',
      'Usar el botón "Pantalla completa" para operar Sector Pelvín: mostrar apertura sin bloqueo, vista Compañía/Cuadrilla, oficiales por clave radial, Panel Personal con drag & drop, Vista RF y cierre auditado de mayday.',
      'Aclarar que P7 ya está implementada: el servidor exporta 4 CSV (SCI 211, SCI 204, registro completo y despliegues); hoy con Comandancia/GTO (T0.7) validamos ajustar el formato provisorio al oficial de Bomberos de Chile.',
      'Destacar la coexistencia híbrida (D93): si hay menos beacons que voluntarios, el sistema contabiliza igual a todo el personal (1 beacon por líder de cuadrilla o cuadrillas sin equipo) sin mezclar telemetría RF con dotación manual.',
      'Destacar la plantilla nacional .xlsx (D92, sin datos médicos, alineada a Ley 21.719) y el estado real: app tablet Android Capacitor (P5b) e ingesta Meshtastic sin hardware (P8a) ya están en código; falta compilar la .apk y recibir nodos físicos (P8b/T1.1).',
      'Seguridad en la red del PM: la tablet se empareja una vez con un QR y un token (D101). Si el servidor deja de procesar paquetes, la pantalla muestra "contabilidad detenida" (D104).',
      'Subrayar la franja de MODO SOMBRA: en validación real nadie decide con el sistema.',
    ],
    fuentes: 'plan-prototipo-ci.md · D39 · D40 · D85–D93 · D101 · D104 · P5b · P7 · P8a · P9a',
    disposicion: 'amplia',
  },
  {
    id: 'conversacion',
    nombre: 'Conversación',
    titulo: 'Qué necesitamos hoy y qué validamos juntos',
    puntos: [
      'Autorización escrita de Comandancia (G0) y enlace con la operativa del GTO.',
      'Validación de montaje forestal, formularios SCI 211/204, cuadrillas, WiFi del PM y modo sombra.',
    ],
    duracion: 45,
    notas: [
      'Cerrar con un pedido concreto a Comandancia: autorización escrita (requisito G0 antes de ensayos con personas) y coordinar reunión técnica con el GTO (T0.7).',
      'Repasar los 5 puntos operativos proyectados junto a la base Pendientes y Validación GTO en Notion; en T0.7 también se cierran estación meteorológica portátil del PM, formato UTM/dictado por radio y manejo de nodo no identificado (D77).',
      'Abrir espacio para preguntas del Comandante y del Superintendente.',
    ],
    fuentes: 'Notion: Pendientes y Validación GTO · Hitos y Tareas (T0.2, T0.7, G0)',
    disposicion: 'completa',
  },
];

/** Índice de la portada: los nombres cortos de las secciones. */
export const INDICE = SECCIONES.map((s) => s.nombre);

/** URL de la interfaz real del CI (servidor local, puerto de parametros.toml). */
export const URL_INTERFAZ = 'http://localhost:8000';
