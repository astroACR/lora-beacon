// UTM WGS-84 en la interfaz, solo para dibujar (D39: proj4 en la web solo para la grilla). Las UTM que
// se muestran y exportan las calcula el servidor (D36, SIS-UBI-07); aquí se proyectan los rastros en
// el mapa de grilla y las líneas de la grilla sobre el mapa topográfico. Zona y hemisferio vienen de
// los parámetros ([geo], PROVISORIO hasta el GTO), forzados como en el servidor.

import proj4 from 'proj4';

const WGS84 = 'EPSG:4326';
const convertidores = new Map<string, proj4.Converter>();

function convertidor(zona: number, hemisferio: string): proj4.Converter {
  const clave = `${zona}${hemisferio}`;
  let c = convertidores.get(clave);
  if (!c) {
    const sur = hemisferio === 'S' ? ' +south' : '';
    c = proj4(WGS84, `+proj=utm +zone=${zona}${sur} +datum=WGS84 +units=m +no_defs`);
    convertidores.set(clave, c);
  }
  return c;
}

/** [este, norte] en metros. */
export function aUtm(lat: number, lon: number, zona: number, hemisferio: string): [number, number] {
  const [e, n] = convertidor(zona, hemisferio).forward([lon, lat]);
  return [e, n];
}

/** [lon, lat] en grados. */
export function desdeUtm(este: number, norte: number, zona: number, hemisferio: string): [number, number] {
  const [lon, lat] = convertidor(zona, hemisferio).inverse([este, norte]);
  return [lon, lat];
}
