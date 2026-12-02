// Estructura de la presentación (aprobada el 02-12-2026). Público: comandante y superintendente del
// Cuerpo de Bomberos de Peñaflor. Máximo 10 minutos, con tiempo para validación y conversación.
// Cada sección es por ahora un placeholder: título, guion previsto y el recuadro donde irá su
// animación. Las animaciones se construyen una a una, cuando el autor lo indique.

export interface Seccion {
  /** Nombre corto: el del índice de la portada y de la barra superior. */
  nombre: string;
  /** Titular de la diapositiva. */
  titulo: string;
  /** Tiempo previsto, en segundos. */
  duracion: number;
  /** Guion: lo que se cuenta en la sección. */
  guion: string[];
  /** Qué irá en el recuadro visual. */
  visual: { etiqueta: string; detalle: string };
  /** Lo que falta para construirla. */
  pendiente?: string;
  /** Documentos o decisiones de donde sale el contenido. */
  fuentes: string;
}

export const SECCIONES: Seccion[] = [
  {
    nombre: 'La idea',
    titulo: 'Saber quién está, desde cuándo, en qué estado y con qué tarea',
    duracion: 60,
    guion: [
      'El problema hoy: cómo se lleva la cuenta del personal en un incendio forestal.',
      'Qué es LoRa Beacon: contabilidad automática del personal desplegado para el comandante del incidente.',
      'Complementa el SCI y el PASS; no los reemplaza. Funciona sin internet.',
      'Crece por versiones: V1 forestal, V2 estructural, V3 búsqueda RIT.',
    ],
    visual: { etiqueta: 'Línea de versiones', detalle: 'V1 → V2 → V3 sobre una línea de tiempo corta' },
    pendiente: 'El problema hoy: lo describes tú (cómo se cuenta al personal en Peñaflor). No está en los documentos.',
    fuentes: 'contexto-proyecto.md · D12',
  },
  {
    nombre: 'El dispositivo',
    titulo: 'Un nodo que el bombero lleva puesto',
    duracion: 75,
    guion: [
      'Qué lleva: radio LoRa, GPS, acelerómetro, botón de mayday y batería.',
      'Selector de 2 posiciones: nodo del bombero o infraestructura (repetidor o gateway).',
      'Dónde va montado, sin modificar el EPP.',
      'Revisiones: A con kit WisBlock, B con base propia y C con PCB propia.',
    ],
    visual: {
      etiqueta: 'Modelo 3D (.stl)',
      detalle: 'Gira siguiendo el mouse, sobre negro; rótulos que apuntan a cada parte',
    },
    pendiente: 'El archivo .stl. Con las piezas por separado se puede hacer una vista explosionada.',
    fuentes: 'Anexo A de la ERS · D37 · handoff-pcb-revb.md',
  },
  {
    nombre: 'Cómo funciona',
    titulo: 'El nodo informa solo; el bombero no tiene que hacer nada',
    duracion: 75,
    guion: [
      'Latido cada 60 s con posición: el comandante sabe dónde está.',
      'Sin reporte a los 135 s sin latidos.',
      'Inmóvil tras 150 s sin moverse.',
      'Alerta térmica a 60 °C.',
      'Mayday: el bombero mantiene el botón 5 s; también se puede cancelar.',
    ],
    visual: {
      etiqueta: 'Un beacon sobre el mapa',
      detalle: 'Pasa por cada estado en una línea de tiempo, con las mismas formas de la interfaz',
    },
    fuentes: 'Tabla 4.1 de la ERS · D28 · D50',
  },
  {
    nombre: 'Hasta el gateway',
    titulo: 'Los nodos se pasan el mensaje hasta el puesto de mando',
    duracion: 75,
    guion: [
      'Malla de radio: cada nodo reenvía, hasta 3 saltos.',
      'Repetidor de campo con la antena en altura para cubrir quebradas.',
      'El mayday va directo al gateway, con confirmación de llegada, y además se difunde de respaldo.',
      'Gateway conectado por USB al computador del puesto de mando.',
      'Detalle técnico mínimo: 915 MHz, sin internet, canal privado.',
    ],
    visual: {
      etiqueta: 'Esquema de la malla a pantalla completa',
      detalle: 'El mismo de la portada: el mensaje salta de nodo en nodo hasta el PM',
    },
    fuentes: 'D11 · D19 · D28 · D29 · D60–D62',
  },
  {
    nombre: 'El software',
    titulo: 'Lo que ve el comandante del incidente',
    duracion: 120,
    guion: [
      'Computador en el puesto de mando con el servidor local; tablet por WiFi local.',
      'Demo en vivo: vista operativa sobre el mapa de Peñaflor, con beacons moviéndose.',
      'Un mayday entra, el comandante lo reconoce y lo cierra.',
      'Exportación para los formularios SCI 211 y 204.',
      'Modo sombra: durante la validación nadie decide con el sistema.',
    ],
    visual: {
      etiqueta: 'Demo en vivo',
      detalle: 'La interfaz real con el simulador; si falla, la réplica animada de respaldo',
    },
    pendiente: 'Mapa de Peñaflor en PMTiles (hoy está el de Padre Hurtado): se genera con scripts/generar_mapa.py.',
    fuentes: 'plan-prototipo-ci.md · D39 · D40',
  },
  {
    nombre: 'Conversación',
    titulo: 'Lo que necesitamos validar con ustedes',
    duracion: 45,
    guion: [
      'Montaje del nodo en el equipo forestal.',
      'Formato oficial de los formularios SCI 211 y 204.',
      'Cómo se organizan las cuadrillas en un incidente.',
      'Red WiFi del puesto de mando.',
      'Próximo paso: pruebas en modo sombra durante ejercicios.',
    ],
    visual: { etiqueta: 'Preguntas abiertas', detalle: 'Lista breve; el resto del tiempo es conversación' },
    fuentes: 'informacion-por-validar.md · hitos-v1-v2-v3.md',
  },
];

/** Índice de la portada: los nombres cortos de las secciones. */
export const INDICE = SECCIONES.map((s) => s.nombre);

/** URL de la interfaz real del CI (servidor local, puerto de parametros.toml). */
export const URL_INTERFAZ = 'http://localhost:8000';
