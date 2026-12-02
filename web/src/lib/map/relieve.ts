// Lectura de los mapas offline (D39): la librería `pmtiles` lee cada tesela del archivo del servidor
// con peticiones Range, y MapLibre la recibe por el protocolo pmtiles://. Las curvas de nivel
// (SW-UI-11) las genera maplibre-contour en el navegador desde el relieve; su gestor lee también el
// relieve desde el PMTiles (su lector por defecto haría un fetch por URL, que no existe aquí).
// Corre en el hilo principal (worker: false): son pocas teselas de relieve por zona.

import mlcontour from 'maplibre-contour';
import { addProtocol, setWorkerUrl } from 'maplibre-gl';
// MapLibre 6 calcula la URL de su worker en tiempo de ejecución (junto a su propio .mjs), así que el
// empaquetador no lo copia: se empaqueta aquí y se le indica la URL. Queda dentro de web/dist.
import urlTrabajador from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { PMTiles, Protocol } from 'pmtiles';
import type { CapaTerreno } from '../stores/mapas.svelte';

setWorkerUrl(urlTrabajador);

// Separación de las curvas por zoom, en metros: [menor, maestra]. Constantes de dibujo, como los pasos
// de la grilla, no parámetros del sistema. El relieve de Chile es de 30 m (Copernicus GLO-30): bajo
// 10 m de separación las curvas inventarían detalle que el dato no tiene.
const SEPARACION_CURVAS_M: Record<number, [number, number]> = {
  9: [200, 1000],
  10: [100, 500],
  11: [50, 250],
  12: [25, 100],
  13: [20, 100],
  14: [10, 50],
};
const CACHE_TESELAS = 100;
const ESPERA_MAXIMA_MS = 10_000;
const PATRON = 'pmtiles-dem/{z}/{x}/{y}';

let protocolo: Protocol | null = null;
const archivos = new Map<string, PMTiles>();

/** URL absoluta: en la app de la tablet (D40) el servidor no es el origen de la página. */
export function absoluta(url: string): string {
  return new URL(url, window.location.href).href;
}

/** El archivo PMTiles de esa URL, registrado en el protocolo pmtiles:// de MapLibre (una vez). */
export function archivo(url: string): PMTiles {
  if (!protocolo) {
    protocolo = new Protocol();
    addProtocol('pmtiles', protocolo.tile);
  }
  let p = archivos.get(url);
  if (!p) {
    p = new PMTiles(url);
    protocolo.add(p);
    archivos.set(url, p);
  }
  return p;
}

/** Registra en MapLibre el generador de curvas de esta zona y devuelve la URL de sus teselas. */
export function fuenteCurvas(id: string, url: string, t: CapaTerreno): string {
  const pm = archivo(url);
  const tipo = t.tipo_tesela === 'png' ? 'image/png' : `image/${t.tipo_tesela}`;
  const encoding = t.codificacion;
  const dem = new mlcontour.DemSource({ url: PATRON, id, encoding, maxzoom: t.max_zoom, minzoom: t.min_zoom, sparse: true, worker: false });
  dem.manager = new mlcontour.LocalDemManager({
    demUrlPattern: PATRON,
    cacheSize: CACHE_TESELAS,
    encoding,
    maxzoom: t.max_zoom,
    minzoom: t.min_zoom,
    sparse: true, // fuera de la zona no hay relieve: esa tesela vecina se omite sin error
    timeoutMs: ESPERA_MAXIMA_MS,
    getTile: async (ruta, abortar) => {
      const [z, x, y] = ruta.split('/').slice(-3).map(Number);
      const r = await pm.getZxy(z, x, y, abortar.signal);
      if (!r) throw Object.assign(new Error(`sin relieve en ${z}/${x}/${y}`), { status: 404 });
      return { data: new Blob([r.data], { type: tipo }) };
    },
  });
  dem.setupMaplibre({ addProtocol });
  return dem.contourProtocolUrl({
    thresholds: SEPARACION_CURVAS_M,
    elevationKey: 'ele',
    levelKey: 'level',
    contourLayer: 'contours',
    overzoom: 1, // con teselas de 512 px, mejor rendimiento (documentación de maplibre-contour)
  });
}
