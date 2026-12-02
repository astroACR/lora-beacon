// Estilo de MapLibre para el mapa topográfico offline (SW-UI-04, SW-UI-11, D34, D39).
//
// * Solo colores de los tokens (web/src/lib/styles/tokens.css), leídos en tiempo de ejecución: al
//   cambiar el tema se vuelve a armar el estilo y MapLibre aplica la diferencia. Sin verdes ni rojos
//   de fondo: el verde es "OK" y el rojo, el mayday (D34); la vegetación la cuentan el relieve y las
//   curvas, no un color.
// * Capas del esquema v4 de Protomaps (OpenStreetMap): tierra, uso de suelo urbano, agua (polígonos
//   y cauces, que en un forestal son las quebradas), caminos y senderos, edificios y nombres.
// * Relieve: sombreado (hillshade) y curvas de nivel generadas en el navegador (maplibre-contour).
// * Vista satélite (D87, opcional): la imagen Sentinel-2 reemplaza el suelo, el uso urbano, el agua y
//   el sombreado; encima siguen cauces, curvas, caminos y nombres. Va atenuada (menos saturación y
//   brillo, más en oscuro) para que los marcadores de estado conserven su contraste (D34).
// * Nada se pide fuera del origen local: teselas por pmtiles:// (Range al servidor) y glifos desde
//   /glifos (Noto Sans, OFL, incluidos en la compilación).

import type { ExpressionSpecification, LayerSpecification, SourceSpecification, StyleSpecification } from 'maplibre-gl';

export const FUENTE = ['Noto Sans Regular'];
export const FUENTE_AGUA = ['Noto Sans Italic'];

export interface Colores {
  fondo: string;
  curva: string;
  curvaMaestra: string;
  agua: string;
  camino: string;
  borde: string;
  urbano: string;
  texto: string;
  textoSecundario: string;
  sombra: string;
  luz: string;
}

/** Colores del tema vigente (los tokens ya resueltos por el navegador). */
export function leerColores(): Colores {
  const css = getComputedStyle(document.documentElement);
  const v = (nombre: string) => css.getPropertyValue(nombre).trim();
  return {
    fondo: v('--mapa-fondo'),
    curva: v('--mapa-curva'),
    curvaMaestra: v('--color-borde-suave'),
    agua: v('--mapa-quebrada'),
    camino: v('--color-fondo-superficie'),
    borde: v('--color-borde-suave'),
    urbano: v('--color-fondo-superficie-alt'),
    texto: v('--color-texto-primario'),
    textoSecundario: v('--color-texto-secundario'),
    sombra: v('--gris-950'),
    luz: v('--gris-0'),
  };
}

export interface FuentesEstilo {
  base: string | null; // pmtiles://…
  terreno: {
    url: string;
    tamano: number;
    codificacion: 'terrarium' | 'mapbox';
    maxZoom: number;
    limites: [number, number, number, number]; // las curvas no se piden fuera de la zona
  } | null;
  curvas: string | null; // URL del protocolo de maplibre-contour
  satelite: {
    url: string; // pmtiles://…
    minZoom: number;
    maxZoom: number;
    limites: [number, number, number, number];
  } | null;
}

// Capas que la imagen satelital reemplaza: ella ya muestra el suelo, lo construido, el agua y las sombras.
const BAJO_SATELITE = new Set(['urbano', 'agua', 'edificios', 'sombreado']);
const TAMANO_TESELA_SATELITE = 256;

const nombre: ExpressionSpecification = ['coalesce', ['get', 'name:es'], ['get', 'name']];
const poligono: ExpressionSpecification = ['in', ['geometry-type'], ['literal', ['Polygon', 'MultiPolygon']]];
const linea: ExpressionSpecification = ['in', ['geometry-type'], ['literal', ['LineString', 'MultiLineString']]];
const URBANO = ['residential', 'commercial', 'industrial', 'retail', 'railway', 'school', 'university', 'hospital', 'military'];

function capasBase(c: Colores, oscuro: boolean): LayerSpecification[] {
  const s = 'base';
  // Caminos: en claro, blancos con borde gris (como un mapa impreso); en oscuro, la superficie es casi
  // del color del fondo, así que el camino va en gris medio con borde oscuro (alto contraste, D34).
  const via = oscuro ? c.borde : c.camino;
  const viaBorde = oscuro ? c.urbano : c.borde;
  const ancho = (z12: number, z16: number): ExpressionSpecification => ['interpolate', ['exponential', 1.6], ['zoom'], 12, z12, 16, z16];
  // Ancho según el tipo: MapLibre exige el interpolate por zoom arriba y el match adentro.
  const anchoPorTipo = (tabla: Record<string, [number, number]>, otro: [number, number]): ExpressionSpecification => {
    const enZoom = (i: 0 | 1): ExpressionSpecification => ['match', ['get', 'kind'], ...Object.entries(tabla).flatMap(([k, v]) => [k, v[i]]), otro[i]] as unknown as ExpressionSpecification;
    return ['interpolate', ['exponential', 1.6], ['zoom'], 12, enZoom(0), 16, enZoom(1)];
  };
  return [
    { id: 'tierra', type: 'fill', source: s, 'source-layer': 'earth', paint: { 'fill-color': c.fondo } },
    {
      id: 'urbano',
      type: 'fill',
      source: s,
      'source-layer': 'landuse',
      filter: ['in', ['get', 'kind'], ['literal', URBANO]],
      paint: { 'fill-color': c.urbano, 'fill-opacity': oscuro ? 0.5 : 0.7 },
    },
    { id: 'agua', type: 'fill', source: s, 'source-layer': 'water', filter: poligono, paint: { 'fill-color': c.agua } },
    {
      id: 'cauces',
      type: 'line',
      source: s,
      'source-layer': 'water',
      filter: linea,
      paint: { 'line-color': c.agua, 'line-width': anchoPorTipo({ river: [1.5, 5] }, [0.8, 2.5]) },
    },
    { id: 'edificios', type: 'fill', source: s, 'source-layer': 'buildings', minzoom: 14, paint: { 'fill-color': c.borde, 'fill-opacity': 0.45 } },
    {
      id: 'senderos',
      type: 'line',
      source: s,
      'source-layer': 'roads',
      filter: ['==', ['get', 'kind'], 'path'],
      minzoom: 13,
      paint: { 'line-color': c.textoSecundario, 'line-width': ancho(0.6, 1.6), 'line-dasharray': [3, 2] },
    },
    {
      id: 'caminos-borde',
      type: 'line',
      source: s,
      'source-layer': 'roads',
      filter: ['in', ['get', 'kind'], ['literal', ['highway', 'major_road', 'minor_road']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': viaBorde, 'line-width': anchoPorTipo({ highway: [3, 12], major_road: [2.4, 10] }, [1.2, 7]) },
    },
    {
      id: 'caminos',
      type: 'line',
      source: s,
      'source-layer': 'roads',
      filter: ['in', ['get', 'kind'], ['literal', ['highway', 'major_road', 'minor_road']]],
      layout: { 'line-cap': 'round', 'line-join': 'round' },
      paint: { 'line-color': via, 'line-width': anchoPorTipo({ highway: [1.8, 9], major_road: [1.4, 7.5] }, [0.5, 5]) },
    },
  ];
}

function capasNombres(c: Colores): LayerSpecification[] {
  const s = 'base';
  const halo = { 'text-halo-color': c.fondo, 'text-halo-width': 1.5 };
  return [
    {
      id: 'nombres-agua',
      type: 'symbol',
      source: s,
      'source-layer': 'water',
      filter: linea,
      minzoom: 13,
      layout: { 'text-field': nombre, 'text-font': FUENTE_AGUA, 'text-size': 11, 'symbol-placement': 'line' },
      paint: { 'text-color': c.textoSecundario, ...halo },
    },
    {
      id: 'nombres-caminos',
      type: 'symbol',
      source: s,
      'source-layer': 'roads',
      minzoom: 14,
      layout: { 'text-field': nombre, 'text-font': FUENTE, 'text-size': 10, 'symbol-placement': 'line' },
      paint: { 'text-color': c.textoSecundario, ...halo },
    },
    {
      id: 'nombres-lugares',
      type: 'symbol',
      source: s,
      'source-layer': 'places',
      filter: ['in', ['get', 'kind'], ['literal', ['locality', 'neighbourhood', 'macrohood']]],
      layout: { 'text-field': nombre, 'text-font': FUENTE, 'text-size': ['match', ['get', 'kind'], 'locality', 14, 11], 'text-max-width': 8 },
      paint: { 'text-color': c.texto, ...halo },
    },
  ];
}

function capasRelieve(c: Colores, f: FuentesEstilo, oscuro: boolean): LayerSpecification[] {
  const capas: LayerSpecification[] = [];
  if (f.terreno) {
    capas.push({
      id: 'sombreado',
      type: 'hillshade',
      source: 'terreno',
      paint: {
        'hillshade-shadow-color': c.sombra,
        'hillshade-highlight-color': c.luz,
        'hillshade-accent-color': c.sombra,
        'hillshade-exaggeration': oscuro ? 0.35 : 0.25,
      },
    });
  }
  if (f.curvas) {
    capas.push(
      {
        id: 'curvas',
        type: 'line',
        source: 'curvas',
        'source-layer': 'contours',
        paint: { 'line-color': ['match', ['get', 'level'], 1, c.curvaMaestra, c.curva], 'line-width': ['match', ['get', 'level'], 1, 1.2, 0.7] },
      },
      {
        id: 'cotas',
        type: 'symbol',
        source: 'curvas',
        'source-layer': 'contours',
        filter: ['==', ['get', 'level'], 1],
        layout: { 'symbol-placement': 'line', 'text-field': ['concat', ['number-format', ['get', 'ele'], {}], ' m'], 'text-font': FUENTE, 'text-size': 10 },
        paint: { 'text-color': c.textoSecundario, 'text-halo-color': c.fondo, 'text-halo-width': 1.5 },
      },
    );
  }
  return capas;
}

export function armarEstilo(c: Colores, f: FuentesEstilo, oscuro: boolean, glifos: string, satelite = false): StyleSpecification {
  const sources: Record<string, SourceSpecification> = {};
  if (f.base) sources.base = { type: 'vector', url: f.base };
  if (f.terreno) {
    sources.terreno = { type: 'raster-dem', url: f.terreno.url, tileSize: f.terreno.tamano, encoding: f.terreno.codificacion };
  }
  if (f.curvas && f.terreno) {
    sources.curvas = { type: 'vector', tiles: [f.curvas], maxzoom: f.terreno.maxZoom + 3, bounds: f.terreno.limites };
  }
  let capas: LayerSpecification[] = [
    { id: 'fondo', type: 'background', paint: { 'background-color': c.fondo } },
    ...(f.base ? [...capasBase(c, oscuro), ...capasNombres(c)] : []),
    ...capasRelieve(c, f, oscuro),
  ];
  if (satelite && f.satelite) {
    sources.satelite = {
      type: 'raster',
      url: f.satelite.url,
      tileSize: TAMANO_TESELA_SATELITE,
      minzoom: f.satelite.minZoom,
      maxzoom: f.satelite.maxZoom, // más cerca, MapLibre amplía la imagen del último zoom
      bounds: f.satelite.limites,
    };
    capas = capas.filter((capa) => !BAJO_SATELITE.has(capa.id));
    capas.push({
      id: 'satelite',
      type: 'raster',
      source: 'satelite',
      paint: {
        'raster-saturation': oscuro ? -0.45 : -0.25,
        'raster-brightness-max': oscuro ? 0.6 : 0.92,
        'raster-fade-duration': 0,
      },
    });
  }
  // El sombreado va sobre el suelo y bajo el agua y los caminos; las curvas, bajo los caminos; las
  // cotas y los nombres, arriba de todo.
  capas.sort((a, b) => ORDEN.indexOf(a.id) - ORDEN.indexOf(b.id));
  return { version: 8, glyphs: glifos, sources, layers: capas };
}

const ORDEN = [
  'fondo',
  'tierra',
  'satelite',
  'urbano',
  'sombreado',
  'agua',
  'cauces',
  'curvas',
  'edificios',
  'senderos',
  'caminos-borde',
  'caminos',
  'cotas',
  'nombres-agua',
  'nombres-caminos',
  'nombres-lugares',
];
