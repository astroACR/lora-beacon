// Datos de demostración, todos inventados (nunca datos reales de voluntarios).
// Las posiciones están en unidades del mapa procedural (topografia.ts, 1000 × 560).

export type EstadoDemo = 'ok' | 'inmovil' | 'sin_reporte' | 'mayday';

export interface Cuadrilla {
  id: string;
  nombre: string;
}

export interface BeaconDemo {
  id: string;
  nombre: string;
  cuadrilla: string;
  lider?: boolean;
  x: number;
  y: number;
  estado: EstadoDemo;
  /** Segundos desde el último contacto al iniciar la animación. */
  contacto: number;
  /** Segundos desplegado al iniciar la animación. */
  desplegado: number;
}

export const CUADRILLAS: Cuadrilla[] = [
  { id: 'C1', nombre: 'Ataque flanco norte' },
  { id: 'C2', nombre: 'Liquidación cauce' },
  { id: 'C3', nombre: 'Línea de control sur' },
];

// 3 grupos de 4, un solo evento por grupo: inmóvil (C1), mayday (C2), sin reporte (C3).
export const BEACONS: BeaconDemo[] = [
  { id: 'LB-01', nombre: 'A. Rojas', cuadrilla: 'C1', lider: true, x: 300, y: 150, estado: 'ok', contacto: 6, desplegado: 9660 },
  { id: 'LB-02', nombre: 'M. Contreras', cuadrilla: 'C1', x: 338, y: 138, estado: 'ok', contacto: 14, desplegado: 9660 },
  { id: 'LB-03', nombre: 'P. Silva', cuadrilla: 'C1', x: 352, y: 182, estado: 'inmovil', contacto: 9, desplegado: 9660 },
  { id: 'LB-04', nombre: 'C. Muñoz', cuadrilla: 'C1', x: 312, y: 196, estado: 'ok', contacto: 3, desplegado: 9660 },

  { id: 'LB-05', nombre: 'J. Soto', cuadrilla: 'C2', lider: true, x: 585, y: 330, estado: 'ok', contacto: 11, desplegado: 7380 },
  { id: 'LB-06', nombre: 'F. Díaz', cuadrilla: 'C2', x: 622, y: 318, estado: 'ok', contacto: 2, desplegado: 7380 },
  { id: 'LB-07', nombre: 'R. Fuentes', cuadrilla: 'C2', x: 640, y: 360, estado: 'mayday', contacto: 1, desplegado: 7380 },
  { id: 'LB-08', nombre: 'L. Torres', cuadrilla: 'C2', x: 598, y: 372, estado: 'ok', contacto: 8, desplegado: 7380 },

  { id: 'LB-09', nombre: 'V. Araya', cuadrilla: 'C3', lider: true, x: 790, y: 455, estado: 'ok', contacto: 5, desplegado: 4020 },
  { id: 'LB-10', nombre: 'S. Morales', cuadrilla: 'C3', x: 828, y: 444, estado: 'ok', contacto: 17, desplegado: 4020 },
  { id: 'LB-11', nombre: 'N. Pizarro', cuadrilla: 'C3', x: 846, y: 486, estado: 'sin_reporte', contacto: 192, desplegado: 4020 },
  { id: 'LB-12', nombre: 'D. Vega', cuadrilla: 'C3', x: 806, y: 498, estado: 'ok', contacto: 12, desplegado: 4020 },
];

export const DATOS_TECNICOS = [
  'LoRa 915 MHz · región ANZ',
  'Preset MediumFast',
  'Meshtastic 2.7.26',
  '≤ 27 dBm EIRP',
  'Malla sin internet',
  'Servidor local',
  'Complementa SCI y PASS',
];

export const INDICE = ['La idea', 'El dispositivo', 'Funcionamiento físico', 'Funcionamiento lógico', 'El software'];
