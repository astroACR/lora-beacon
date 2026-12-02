// Zonas con mapa offline (GET /api/mapas, SW-UI-04). Se piden una vez por instancia del servidor:
// los mapas se generan antes del incidente (scripts/generar_mapa.py), no cambian durante él. Sin
// zonas, o si la lista no llega, el mapa usa la grilla UTM (D36).

import { obtener } from '../api/cliente';

export interface CapaMapa {
  url: string;
  tipo_tesela: string;
  min_zoom: number;
  max_zoom: number;
  limites: [number, number, number, number]; // oeste, sur, este, norte
}

export interface CapaTerreno extends CapaMapa {
  codificacion: 'terrarium' | 'mapbox';
  tamano_tesela: number;
}

export interface ZonaMapa {
  zona: string;
  nombre: string;
  base: CapaMapa | null;
  terreno: CapaTerreno | null;
  satelite: CapaMapa | null; // D87: imagen Sentinel-2, opcional
  atribucion: string[];
  generado: string | null;
}

/** Vista del mapa topográfico (D87): el mapa de OpenStreetMap o la imagen satelital debajo de los
 *  caminos, las curvas y los nombres. Preferencia de cada equipo, como el tema. */
export type VistaMapa = 'mapa' | 'satelite';
const CLAVE_VISTA = 'lb-vista-mapa';

function leerVista(): VistaMapa {
  try {
    return localStorage.getItem(CLAVE_VISTA) === 'satelite' ? 'satelite' : 'mapa';
  } catch {
    return 'mapa';
  }
}

export const mapas = $state({ zonas: [] as ZonaMapa[], cargado: false, vista: leerVista() });

export function cambiarVista(): void {
  mapas.vista = mapas.vista === 'mapa' ? 'satelite' : 'mapa';
  try {
    localStorage.setItem(CLAVE_VISTA, mapas.vista);
  } catch {
    // Preferencia visual: si no se puede guardar, solo vale en esta sesión.
  }
}

let pedida = '';

/** Pide la lista para esta instancia del servidor (una vez por arranque del servidor). */
export async function cargarMapas(instancia: string): Promise<void> {
  if (!instancia || pedida === instancia) return;
  pedida = instancia;
  try {
    const r = await obtener<{ zonas: ZonaMapa[] }>('/api/mapas');
    mapas.zonas = r.zonas;
  } catch {
    pedida = ''; // se reintenta con el próximo cambio de instancia o recarga
    mapas.zonas = [];
  }
  mapas.cargado = true;
}

function limites(z: ZonaMapa): [number, number, number, number] | null {
  return z.base?.limites ?? z.terreno?.limites ?? z.satelite?.limites ?? null;
}

function area(z: ZonaMapa): number {
  const l = limites(z);
  return l ? (l[2] - l[0]) * (l[3] - l[1]) : 0;
}

function contiene(z: ZonaMapa, lon: number, lat: number): boolean {
  const l = limites(z);
  return !!l && lon >= l[0] && lon <= l[2] && lat >= l[1] && lat <= l[3];
}

/** La zona que se muestra: la que contiene el centro de las posiciones (la más chica, si hay varias:
 *  la de más detalle); sin posiciones, la más grande (la jurisdicción). Si ninguna contiene las
 *  posiciones, null: el mapa cae a la grilla UTM, que siempre las muestra a todas. */
export function elegirZona(zonas: ZonaMapa[], posiciones: { lat: number; lon: number }[]): ZonaMapa | null {
  const conLimites = zonas.filter((z) => limites(z));
  if (!conLimites.length) return null;
  if (!posiciones.length) return [...conLimites].sort((a, b) => area(b) - area(a))[0];
  const lat = posiciones.reduce((s, p) => s + p.lat, 0) / posiciones.length;
  const lon = posiciones.reduce((s, p) => s + p.lon, 0) / posiciones.length;
  const candidatas = conLimites.filter((z) => contiene(z, lon, lat)).sort((a, b) => area(a) - area(b));
  return candidatas[0] ?? null;
}

export function limitesZona(z: ZonaMapa): [number, number, number, number] {
  return limites(z) ?? [-180, -85, 180, 85];
}
