<script lang="ts" module>
  import type { EstadoBombero, Utm } from '../api/tipos';
  import type { PuntoRastro } from '../stores/rastros.svelte';

  export interface Marcador {
    clave: string;
    clase: 'bombero' | 'no_identificado' | 'sin_enlazar' | 'repetidor' | 'gateway';
    estado: EstadoBombero | 'no_identificado';
    etiqueta: string;
    lat: number;
    lon: number;
    utm: Utm;
    dispositivoId?: string | null;
    nombre?: string | null;
    caracterizado?: boolean;
    codigoOficial?: string | null;
    rango?: string | null;
    companiaColor?: string | null;
    companiaNombre?: string | null;
    dotacionBadge?: number | null; // D93: badge ×N en beacon de cuadrilla con personal sin wearable
  }

  export interface Rastro {
    clave: string;
    estado: EstadoBombero | 'sin_dato'; // sin_dato: la reproducción no tiene estado para ese instante (C-058)
    puntos: PuntoRastro[];
  }

  // Fuentes de cada zona, armadas una vez: el generador de curvas guarda su caché de relieve.
  const fuentesPorZona = new Map<string, import('./estilo').FuentesEstilo>();
</script>

<script lang="ts">
  // Mapa de la vista operativa (SW-UI-04, SW-UI-05, SIS-UBI-03, D36, D39).
  //
  // * Con un mapa offline de la zona (maps/, GET /api/mapas): MapLibre dibuja el mapa topográfico
  //   (OpenStreetMap, sombreado y curvas de nivel) y encima va el mismo SVG de siempre, proyectado con
  //   el mapa: grilla UTM, rastros por T_rastro y marcadores por forma (nunca solo por color).
  // * Si la zona trae imagen satelital (D87), el selector "Mapa / Satélite" la pone bajo caminos,
  //   curvas y nombres. La elección queda guardada en el equipo, como el tema.
  // * Sin mapa de la zona (o si falla al cargar): la grilla UTM sola, ajustada a las posiciones, como
  //   desde P4. Ninguno de los dos pide algo fuera de la red local.
  // * El servidor calcula los estados; aquí solo se dibujan. Tocar un marcador abre su tarjeta.
  import 'maplibre-gl/dist/maplibre-gl.css';
  import { Map as MapaLibre, type ErrorEvent as ErrorMapa } from 'maplibre-gl';
  import { untrack, type Snippet } from 'svelte';
  import { urlConToken } from '../api/cliente';
  import { plataforma } from '../plataforma';
  import { cambiarVista, elegirZona, limitesZona, mapas, type VistaMapa, type ZonaMapa } from '../stores/mapas.svelte';
  import { sesion } from '../stores/sesion.svelte';
  import { armarEstilo, leerColores, type FuentesEstilo } from './estilo';
  import { calcularVista, pasoGrilla, textoPaso } from './geometria';
  import { absoluta, archivo, fuenteCurvas } from './relieve';
  import { aUtm, desdeUtm } from './utm';

  interface Props {
    marcadores: Marcador[];
    rastros: Rastro[];
    zona: string; // "19H"
    zonaUtm: number;
    hemisferio: string;
    enfocado: string | null;
    onenfocar: (clave: string | null) => void;
    antiguos: boolean;
    redimensionando?: boolean;
    seleccionando?: boolean;
    onclicmapa?: (lat: number, lon: number) => void;
    oncancelarseleccion?: () => void;
    superpuesto?: Snippet; // controles arriba a la izquierda (clima PM, etiquetas)
    derecha?: Snippet; // controles arriba a la derecha (rastro y rotación)
    notificaciones?: Snippet; // área de notificaciones apiladas sobre el diálogo (esquina inferior izquierda)
    tarjeta?: Snippet; // tarjeta de inspección (esquina inferior izquierda)
  }
  let {
    marcadores,
    rastros,
    zona,
    zonaUtm,
    hemisferio,
    enfocado,
    onenfocar,
    antiguos,
    redimensionando = false,
    seleccionando = false,
    onclicmapa,
    oncancelarseleccion,
    superpuesto,
    derecha,
    notificaciones,
    tarjeta,
  }: Props = $props();

  let ancho = $state(0);
  let alto = $state(0);
  let mostrarEtiquetas = $state(false);
  let hoverClave = $state<string | null>(null);

  // Área de toque de cada marcador (px de radio): con guantes, más grande que la forma. Los rótulos no
  // reciben toques, para que el nombre de un vecino cercano no tape el marcador (hallazgo de P5).
  const RADIO_TOQUE = 12;
  // Zoom máximo al encuadrar y margen alrededor de las posiciones (px): arriba quedan clima/etiquetas
  // y los selectores; a la derecha, los botones de zoom/vista; abajo a la izquierda, notificaciones y diálogo.
  const ZOOM_ENCUADRE = 16;
  const MARGEN_ENCUADRE_PX = { top: 64, bottom: 48, left: 48, right: 72 };
  const ZOOM_MAXIMO = 18;
  // Puntos por línea de la grilla sobre el mapa: en Mercator una línea UTM es casi recta.
  const TRAMOS_GRILLA = 8;

  // --- Zona y modo ------------------------------------------------------------------------------

  // Zona que falló al cargar (archivo borrado, WebGL no disponible): esa zona cae a la grilla.
  let zonaFallida = $state<string | null>(null);
  const zonaElegida = $derived(elegirZona(mapas.zonas, marcadores));
  const zonaActiva = $derived(zonaElegida && zonaElegida.zona !== zonaFallida ? zonaElegida : null);
  const modo = $derived(zonaActiva ? 'topografico' : 'grilla');

  let contenedor = $state<HTMLDivElement | null>(null);
  let lienzoEl = $state<HTMLDivElement | null>(null);
  let mapa: MapaLibre | null = null;
  let listo = $state(false);
  // Sube con cada movimiento del mapa: lo que se proyecta depende de él.
  let version = $state(0);
  let encuadrado = false;

  function fuentes(z: ZonaMapa): FuentesEstilo {
    let f = fuentesPorZona.get(z.zona);
    if (!f) {
      f = armarFuentes(z);
      fuentesPorZona.set(z.zona, f);
    }
    return f;
  }

  function armarFuentes(z: ZonaMapa): FuentesEstilo {
    const pm = (u: string) => {
      // Con --lan los mapas también piden el token (C-051); la URL lo lleva porque pmtiles no pone cabeceras.
      const abs = absoluta(urlConToken(u));
      archivo(abs);
      return abs;
    };
    const base = z.base ? `pmtiles://${pm(z.base.url)}` : null;
    const s = z.satelite;
    const satelite = s ? { url: `pmtiles://${pm(s.url)}`, minZoom: s.min_zoom, maxZoom: s.max_zoom, limites: s.limites } : null;
    const t = z.terreno;
    if (!t) return { base, terreno: null, curvas: null, satelite };
    const dem = pm(t.url);
    return {
      base,
      terreno: { url: `pmtiles://${dem}`, tamano: t.tamano_tesela, codificacion: t.codificacion, maxZoom: t.max_zoom, limites: t.limites },
      curvas: fuenteCurvas(`dem-${z.zona}`, dem, t),
      satelite,
    };
  }

  // Vista que se dibuja: satélite solo si la zona la trae.
  const vista = $derived<VistaMapa>(mapas.vista === 'satelite' && zonaActiva?.satelite ? 'satelite' : 'mapa');

  function estilo(f: FuentesEstilo) {
    return armarEstilo(leerColores(), f, sesion.tema === 'dark', `${window.location.origin}/glifos/{fontstack}/{range}.pbf`, vista === 'satelite');
  }

  function encuadrar(animar: boolean): void {
    if (!mapa || !zonaActiva) return;
    const pts = marcadores.map((m) => [m.lon, m.lat] as [number, number]);
    const [o, s, e, n] = limitesZona(zonaActiva);
    const caja: [[number, number], [number, number]] = pts.length
      ? [
          [Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1]))],
          [Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))],
        ]
      : [
          [o, s],
          [e, n],
        ];
    mapa.fitBounds(caja, { padding: MARGEN_ENCUADRE_PX, maxZoom: ZOOM_ENCUADRE, animate: animar });
  }

  /** Centra suavemente el mapa en una coordenada (usado por [Centrar] de la pila de maydays, D95). */
  export function centrarEn(lat: number, lon: number): void {
    if (!mapa) return;
    mapa.flyTo({ center: [lon, lat], zoom: Math.max(mapa.getZoom(), 16), duration: 350 });
  }

  $effect(() => {
    const z = zonaActiva;
    const div = contenedor;
    if (!z || !div) return;
    let m: MapaLibre;
    let cargado = false;
    try {
      // untrack: el mapa se crea al cambiar de zona, no de tema (el tema lo cambia setStyle, abajo,
      // sin perder el zoom ni el encuadre del operador).
      const inicial = untrack(() => estilo(fuentes(z)));
      m = new MapaLibre({
        container: div,
        style: inicial,
        attributionControl: false, // la atribución va en el pie del mapa
        dragRotate: false, // norte arriba: la grilla UTM se lee así
        pitchWithRotate: false,
        touchPitch: false,
        renderWorldCopies: false,
        maxZoom: ZOOM_MAXIMO,
        bounds: limitesZona(z),
        transformRequest: (reqUrl) => {
          const tok = plataforma.tokenPm();
          if (tok && reqUrl.includes('/api/')) {
            return { url: reqUrl, headers: { 'X-Token-PM': tok } };
          }
          return { url: reqUrl };
        },
      });
      m.touchZoomRotate.disableRotation();
    } catch (e) {
      console.warn('mapa: no se pudo iniciar MapLibre; se usa la grilla UTM', e);
      zonaFallida = z.zona;
      return;
    }
    mapa = m;
    const mover = () => version++;
    m.on('move', mover);
    m.on('resize', mover);
    m.on('load', () => {
      cargado = true;
      listo = true;
      version++;
      if (!encuadrado) {
        encuadrado = true;
        encuadrar(false);
      }
    });
    m.on('error', (e: ErrorMapa) => {
      // Antes de cargar, un error del mapa base o del relieve (archivo borrado o dañado) deja la zona
      // en la grilla. Después, una tesela que falla no cambia de modo (las curvas fuera de la zona se
      // omiten solas).
      const fuente = (e as { sourceId?: string }).sourceId;
      if (!cargado && (fuente === 'base' || fuente === 'terreno' || fuente === undefined)) {
        console.warn('mapa: no se pudo cargar la zona; se usa la grilla UTM', e.error);
        zonaFallida = z.zona;
      }
    });
    return () => {
      m.remove();
      if (mapa === m) mapa = null;
      listo = false;
      encuadrado = false;
    };
  });

  // Tema claro u oscuro (D34) o vista (D87): se vuelve a armar el estilo con los tokens nuevos. Espera
  // un cuadro para que el atributo data-theme ya esté aplicado (lo pone App.svelte).
  $effect(() => {
    void sesion.tema;
    void vista;
    if (!listo || !mapa || !zonaActiva) return;
    const m = mapa;
    const z = zonaActiva;
    const id = requestAnimationFrame(() => m.setStyle(estilo(fuentes(z))));
    return () => cancelAnimationFrame(id);
  });

  // Reajuste fluido de MapLibre al cambiar tamaño del contenedor (divisor táctil o rotación tablet, D96).
  $effect(() => {
    const el = lienzoEl;
    if (!el || typeof ResizeObserver === 'undefined') return;
    let rafId = 0;
    let ultimoMs = 0;
    const agendar = () => {
      if (rafId) return;
      rafId = requestAnimationFrame(() => {
        rafId = 0;
        const ahora = performance.now();
        if (redimensionando && ahora - ultimoMs < 33) {
          agendar();
          return;
        }
        ultimoMs = ahora;
        mapa?.resize();
      });
    };
    const obs = new ResizeObserver(agendar);
    obs.observe(el);
    return () => {
      obs.disconnect();
      if (rafId) cancelAnimationFrame(rafId);
    };
  });

  $effect(() => {
    if (!redimensionando && mapa) {
      const id = requestAnimationFrame(() => mapa?.resize());
      return () => cancelAnimationFrame(id);
    }
  });

  // --- Proyección ------------------------------------------------------------------------------

  type Px = [number, number];
  interface Linea {
    clave: string;
    puntos: string;
    rotulo: string;
    x: number;
    y: number;
  }
  interface Proyeccion {
    marcador: (m: Marcador) => Px;
    punto: (p: PuntoRastro) => Px;
    verticales: Linea[];
    horizontales: Linea[];
    paso: number;
    pasoPx: number;
  }

  const vistaGrilla = $derived(modo === 'grilla' ? calcularVista(marcadores.map((m) => m.utm), ancho, alto) : null);

  function proyeccionTopo(m: MapaLibre): Proyeccion | null {
    if (ancho < 40 || alto < 40) return null;
    const px = (lon: number, lat: number): Px => {
      const p = m.project([lon, lat]);
      return [p.x, p.y];
    };
    const utmDe = (x: number, y: number) => {
      const ll = m.unproject([x, y]);
      return aUtm(ll.lat, ll.lng, zonaUtm, hemisferio);
    };
    const esquinas = [utmDe(0, 0), utmDe(ancho, 0), utmDe(0, alto), utmDe(ancho, alto)];
    const es = esquinas.map((c) => c[0]);
    const ns = esquinas.map((c) => c[1]);
    const [eMin, eMax, nMin, nMax] = [Math.min(...es), Math.max(...es), Math.min(...ns), Math.max(...ns)];
    const escala = ancho / (eMax - eMin); // px por metro, aproximado en la ventana
    const paso = pasoGrilla(escala);
    const abajo = utmDe(ancho / 2, alto)[1];
    const izquierda = utmDe(0, alto / 2)[0];
    const linea = (valores: [number, number][]) => valores.map(([e, n]) => px(...desdeUtm(e, n, zonaUtm, hemisferio)).join(',')).join(' ');
    const tramos = (desde: number, hasta: number) => Array.from({ length: TRAMOS_GRILLA + 1 }, (_, i) => desde + ((hasta - desde) * i) / TRAMOS_GRILLA);
    const verticales: Linea[] = [];
    for (let e = Math.ceil(eMin / paso) * paso; e <= eMax; e += paso) {
      const [x] = px(...desdeUtm(e, abajo, zonaUtm, hemisferio));
      verticales.push({ clave: `e${e}`, puntos: linea(tramos(nMin, nMax).map((n) => [e, n])), rotulo: `${e}E`, x: x + 4, y: alto - 6 });
    }
    const horizontales: Linea[] = [];
    for (let n = Math.ceil(nMin / paso) * paso; n <= nMax; n += paso) {
      const [, y] = px(...desdeUtm(izquierda, n, zonaUtm, hemisferio));
      horizontales.push({ clave: `n${n}`, puntos: linea(tramos(eMin, eMax).map((e) => [e, n])), rotulo: `${n}N`, x: 6, y: y - 4 });
    }
    return {
      marcador: (mk) => px(mk.lon, mk.lat),
      punto: (p) => px(p.lon, p.lat),
      verticales,
      horizontales,
      paso,
      pasoPx: paso * escala,
    };
  }

  const proyeccion = $derived.by((): Proyeccion | null => {
    void version;
    if (modo === 'topografico') return listo && mapa ? proyeccionTopo(mapa) : null;
    const v = vistaGrilla;
    if (!v) return null;
    return {
      marcador: (m) => [v.x(m.utm.este), v.y(m.utm.norte)],
      punto: (p) => [v.x(p.e), v.y(p.n)],
      verticales: v.lineasE.map((e) => ({ clave: `e${e}`, puntos: `${v.x(e)},0 ${v.x(e)},${alto}`, rotulo: `${e}E`, x: v.x(e) + 4, y: alto - 6 })),
      horizontales: v.lineasN.map((n) => ({ clave: `n${n}`, puntos: `0,${v.y(n)} ${ancho},${v.y(n)}`, rotulo: `${n}N`, x: 6, y: v.y(n) - 4 })),
      paso: v.paso,
      pasoPx: v.pasoPx,
    };
  });

  // --- Marcadores y rastros --------------------------------------------------------------------

  // Orden de dibujo: infraestructura abajo, el mayday arriba de todo.
  const PESO: Record<Marcador['estado'], number> = {
    sin_equipo: 0,
    ok: 1,
    bateria_baja: 2,
    sin_reporte: 2,
    no_identificado: 2,
    apagado_termico: 3,
    inmovil: 3,
    cancelado_bombero: 4,
    mayday: 5,
  };
  const esInfra = (m: Marcador) => m.clase === 'repetidor' || m.clase === 'gateway';
  const esOficial = (m: Marcador) => m.clase === 'bombero' && Boolean(m.codigoOficial);
  const prioridadDibujo = (m: Marcador) =>
    m.clase === 'gateway' ? 2 : m.clase === 'repetidor' ? 0 : PESO[m.estado] + (esOficial(m) ? 0.5 : 0);
  const ordenados = $derived([...marcadores].sort((a, b) => prioridadDibujo(a) - prioridadDibujo(b)));

  // Desapilado radial determinista cuando dos o más marcadores coinciden en el mismo punto (ej. PM + cuadrilla en espera).
  const offsetsPx = $derived.by(() => {
    const res = new Map<string, [number, number]>();
    if (!proyeccion) return res;
    const grupos = new Map<string, Marcador[]>();
    for (const m of ordenados) {
      const [x, y] = proyeccion.marcador(m);
      if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
      const key = `${Math.round(x / 8)}:${Math.round(y / 8)}`;
      const lista = grupos.get(key) ?? [];
      lista.push(m);
      grupos.set(key, lista);
    }
    for (const lista of grupos.values()) {
      if (lista.length <= 1) {
        if (lista.length === 1) res.set(lista[0].clave, [0, 0]);
        continue;
      }
      const infras = lista.filter((m) => esInfra(m));
      const noInfra = lista.filter((m) => !esInfra(m));
      infras.forEach((m, i) => {
        res.set(m.clave, infras.length === 1 ? [0, 0] : [i * 18 - (infras.length - 1) * 9, 0]);
      });
      const radio = noInfra.length <= 2 ? 16 : 22;
      noInfra.forEach((m, i) => {
        const ang = (2 * Math.PI * i) / noInfra.length - Math.PI / 2;
        res.set(m.clave, [Math.round(Math.cos(ang) * radio), Math.round(Math.sin(ang) * radio)]);
      });
    }
    return res;
  });

  function posMarcador(m: Marcador): Px {
    if (!proyeccion) return [0, 0];
    const [x, y] = proyeccion.marcador(m);
    const [dx, dy] = offsetsPx.get(m.clave) ?? [0, 0];
    return [x + dx, y + dy];
  }

  const marcadorHover = $derived(
    hoverClave ? ordenados.find((m) => m.clave === hoverClave && !esOficial(m) && !esInfra(m)) ?? null : null,
  );

  function estiloPildoraOficial(estado: Marcador['estado']): { fondo: string; borde: string; texto: string; guion: string } {
    if (estado === 'mayday') {
      return { fondo: 'var(--color-estado-mayday-relleno)', borde: 'var(--color-fondo-superficie)', texto: 'var(--color-estado-mayday-sobre-relleno)', guion: '' };
    }
    if (estado === 'cancelado_bombero') {
      return { fondo: 'var(--color-estado-mayday-fondo)', borde: 'var(--color-estado-mayday-relleno)', texto: 'var(--color-estado-mayday-texto)', guion: '4 2' };
    }
    if (estado === 'inmovil' || estado === 'apagado_termico' || estado === 'bateria_baja') {
      return { fondo: 'var(--color-estado-alerta-fondo)', borde: 'var(--color-estado-alerta-relleno)', texto: 'var(--color-estado-alerta-texto)', guion: '' };
    }
    if (estado === 'sin_reporte') {
      return { fondo: 'var(--color-fondo-superficie)', borde: 'var(--color-estado-sin-reporte-trazo)', texto: 'var(--color-estado-sin-reporte-texto)', guion: '4 2' };
    }
    return { fondo: 'var(--color-fondo-superficie)', borde: 'var(--color-borde-fuerte)', texto: 'var(--color-texto-primario)', guion: '' };
  }

  function destacado(m: Marcador): boolean {
    return m.estado === 'mayday' || m.estado === 'cancelado_bombero' || m.estado === 'inmovil' || m.estado === 'apagado_termico' || m.estado === 'bateria_baja';
  }

  // Color del rastro según el estado actual del bombero (como en la maqueta): mayday, alerta u OK.
  function colorRastro(estado: EstadoBombero | 'sin_dato'): string {
    if (estado === 'mayday' || estado === 'cancelado_bombero') return 'var(--color-estado-mayday-relleno)';
    if (estado === 'inmovil' || estado === 'apagado_termico' || estado === 'bateria_baja') return 'var(--color-estado-alerta-relleno)';
    if (estado === 'sin_reporte' || estado === 'sin_dato') return 'var(--color-estado-sin-reporte-trazo)';
    return 'var(--color-estado-ok-relleno)';
  }

  function tecla(e: KeyboardEvent, clave: string): void {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onenfocar(clave);
    }
  }

  function manejarClicLienzo(e: MouseEvent): void {
    if (!seleccionando || !onclicmapa) return;
    const el = e.currentTarget as HTMLElement;
    const rect = el.getBoundingClientRect();
    const px = e.clientX - rect.left;
    const py = e.clientY - rect.top;
    if (modo === 'topografico' && mapa && listo) {
      const ll = mapa.unproject([px, py]);
      onclicmapa(Number(ll.lat.toFixed(7)), Number(ll.lng.toFixed(7)));
      return;
    }
    if (vistaGrilla) {
      const [lon, lat] = desdeUtm(vistaGrilla.eDesdeX(px), vistaGrilla.nDesdeY(py), zonaUtm, hemisferio);
      onclicmapa(Number(lat.toFixed(7)), Number(lon.toFixed(7)));
    }
  }

  const atribucion = $derived(zonaActiva?.atribucion.join(' · ') ?? '');
</script>

<div
  class="relative flex-1 min-h-[240px] m-2.5 rounded-xl border border-suave overflow-hidden flex flex-col bg-mapa-fondo"
  data-testid="mapa"
  data-modo={modo}
  data-zona={zonaActiva?.zona ?? ''}
  data-vista={modo === 'topografico' ? vista : ''}
>
  <div class="relative flex-1 min-h-0" bind:this={lienzoEl} bind:clientWidth={ancho} bind:clientHeight={alto}>
    {#if modo === 'topografico'}
      <!-- La hoja de MapLibre (sin @layer) pone position: relative en su contenedor y le gana a las
           utilidades de Tailwind: el contenedor va dentro de un envoltorio absoluto. -->
      <div class="absolute inset-0">
        <div class="w-full h-full" bind:this={contenedor} data-testid="mapa-topografico" data-listo={listo}></div>
      </div>
    {/if}
    <svg
      class="absolute inset-0 pointer-events-none"
      width={ancho}
      height={alto}
      role="img"
      aria-label={modo === 'topografico' ? `Mapa topográfico ${zonaActiva?.nombre ?? ''} con grilla UTM` : 'Mapa con grilla UTM'}
    >
      {#if proyeccion}
        {#each proyeccion.verticales as l (l.clave)}
          <polyline points={l.puntos} fill="none" stroke="var(--mapa-grilla)" stroke-width="1" />
          <text x={l.x} y={l.y} fill="var(--color-texto-secundario)" font-size="9" font-weight="600" stroke="var(--mapa-fondo)" stroke-width="2.5" paint-order="stroke">{l.rotulo}</text>
        {/each}
        {#each proyeccion.horizontales as l (l.clave)}
          <polyline points={l.puntos} fill="none" stroke="var(--mapa-grilla)" stroke-width="1" />
          <text x={l.x} y={l.y} fill="var(--color-texto-secundario)" font-size="9" font-weight="600" stroke="var(--mapa-fondo)" stroke-width="2.5" paint-order="stroke">{l.rotulo}</text>
        {/each}

        <!-- SIS-UBI-03: recorrido de cada bombero durante T_rastro, bajo los marcadores. -->
        {#each rastros as r (r.clave)}
          {#if r.puntos.length > 1}
            <polyline
              points={r.puntos.map((p) => proyeccion.punto(p).join(',')).join(' ')}
              fill="none"
              stroke={colorRastro(r.estado)}
              stroke-width="2"
              stroke-opacity="0.6"
              stroke-dasharray="4 3"
              stroke-linejoin="round"
              data-rastro={r.clave}
            />
          {/if}
        {/each}

        {#each ordenados as m (m.clave)}
          {@const [x, y] = posMarcador(m)}
          {@const oficial = esOficial(m)}
          <g
            transform="translate({x}, {y})"
            class="outline-none {seleccionando ? 'pointer-events-none' : 'cursor-pointer pointer-events-auto'}"
            role="button"
            tabindex="0"
            aria-label={oficial ? `${m.rango ?? 'Oficial'} ${m.codigoOficial}` : m.etiqueta}
            onclick={() => onenfocar(m.clave)}
            onkeydown={(e) => tecla(e, m.clave)}
            onmouseenter={() => (hoverClave = m.clave)}
            onmouseleave={() => {
              if (hoverClave === m.clave) hoverClave = null;
            }}
            data-marcador={m.clave}
            data-forma={esInfra(m) ? m.clase : oficial ? 'oficial' : m.estado}
            data-codigo-oficial={m.codigoOficial ?? undefined}
          >
            <desc>{m.etiqueta}</desc>
            {#if oficial}
              {@const est = estiloPildoraOficial(m.estado)}
              {@const textoOf = `★${m.codigoOficial}${m.dotacionBadge ? ` · ×${m.dotacionBadge}` : ''}`}
              {@const anchoP = Math.max(46, textoOf.length * 7.5 + 22)}
              {#if m.estado === 'mayday'}
                <rect x={-anchoP / 2 - 4} y="-16" width={anchoP + 8} height="32" rx="16" fill="var(--color-estado-mayday-relleno)" fill-opacity="0.3" />
              {/if}
              {#if enfocado === m.clave}
                <rect x={-anchoP / 2 - 3} y="-15" width={anchoP + 6} height="30" rx="15" fill="none" stroke="var(--color-accion-primaria)" stroke-width="2.5" />
              {/if}
              <rect
                x={-anchoP / 2}
                y="-12"
                width={anchoP}
                height="24"
                rx="12"
                fill={est.fondo}
                stroke={est.borde}
                stroke-width="2"
                stroke-dasharray={est.guion || undefined}
                data-testid="marcador-oficial"
              />
              <circle cx={-anchoP / 2 + 10} cy="0" r="4" fill={m.companiaColor ?? 'var(--color-estado-ok-relleno)'} stroke="var(--color-fondo-superficie)" stroke-width="1" />
              <text x="5" y="4" text-anchor="middle" font-size="11" font-weight="800" fill={est.texto} font-family="ui-monospace, SFMono-Regular, Menlo, monospace">
                {textoOf}
              </text>
            {:else}
              <circle r={RADIO_TOQUE} fill="transparent" />
              {#if enfocado === m.clave}
                <circle r="13" fill="none" stroke="var(--color-accion-primaria)" stroke-width="2.5" />
              {/if}
              {#if m.clase === 'gateway'}
                <polygon points="0,-13 13,0 0,13 -13,0" fill="var(--color-accion-primaria)" stroke="var(--color-fondo-superficie)" stroke-width="2" />
                <text y="3.5" text-anchor="middle" font-size="9" font-weight="700" fill="var(--color-accion-sobre-primaria)">PM</text>
              {:else if m.clase === 'repetidor'}
                <rect x="-11" y="-11" width="22" height="22" rx="4" fill="var(--color-fondo-superficie)" stroke="var(--color-accion-primaria)" stroke-width="2" />
                <text y="3.5" text-anchor="middle" font-size="9" font-weight="700" fill="var(--color-accion-primaria)">RF</text>
              {:else if m.estado === 'mayday'}
                <circle r="15" fill="var(--color-estado-mayday-relleno)" fill-opacity="0.28" />
                <circle r="8" fill="var(--color-estado-mayday-relleno)" stroke="var(--color-fondo-superficie)" stroke-width="2" />
              {:else if m.estado === 'cancelado_bombero'}
                <circle r="8" fill="var(--color-fondo-superficie)" stroke="var(--color-estado-mayday-relleno)" stroke-width="2.5" stroke-dasharray="3 2" />
              {:else if m.estado === 'sin_reporte'}
                <circle r="7" fill="var(--color-fondo-superficie)" stroke="var(--color-estado-sin-reporte-trazo)" stroke-width="2" stroke-dasharray="3 2" />
              {:else if m.estado === 'inmovil'}
                <polygon points="0,-9 8,6 -8,6" fill="var(--color-estado-alerta-relleno)" stroke="var(--gris-950)" stroke-width="1.5" />
              {:else if m.estado === 'apagado_termico'}
                <polygon points="0,-8 8,0 0,8 -8,0" fill="var(--color-estado-alerta-relleno)" stroke="var(--gris-950)" stroke-width="1.5" />
              {:else if m.estado === 'bateria_baja'}
                <circle r="6.5" fill="var(--color-estado-ok-relleno)" stroke="var(--color-estado-alerta-relleno)" stroke-width="3" />
              {:else if m.estado === 'no_identificado'}
                <rect x="-8" y="-8" width="16" height="16" rx="3" fill="var(--color-fondo-superficie)" stroke="var(--color-borde-fuerte)" stroke-width="2" />
                <text y="4" text-anchor="middle" font-size="11" font-weight="700" fill="var(--color-texto-primario)">?</text>
              {:else}
                <circle r="6.5" fill="var(--color-estado-ok-relleno)" stroke="var(--color-fondo-superficie)" stroke-width="1.5" />
              {/if}
            {/if}
          </g>
        {/each}
        <!-- Rótulos en capa aparte: oficiales ya muestran su píldora; no-oficiales según toggle o alerta crítica. -->
        <g pointer-events="none">
          {#each ordenados as m (`rotulo:${m.clave}`)}
            {#if !esOficial(m) && (mostrarEtiquetas || esInfra(m) || m.estado === 'mayday' || m.estado === 'cancelado_bombero' || m.clase === 'no_identificado')}
              {@const [x, y] = posMarcador(m)}
              <text
                x={x}
                y={y + (esInfra(m) ? 24 : -12)}
                text-anchor="middle"
                font-size="10"
                font-weight={destacado(m) ? 700 : 600}
                fill={m.estado === 'mayday' || m.estado === 'cancelado_bombero' ? 'var(--color-estado-mayday-texto)' : 'var(--color-texto-primario)'}
                stroke="var(--mapa-fondo)"
                stroke-width="3"
                paint-order="stroke"
              >
                {m.etiqueta}
              </text>
            {/if}
          {/each}
        </g>
      {/if}
    </svg>

    {#if modo === 'grilla' && !vistaGrilla && ancho > 0}
      <div class="absolute inset-0 flex items-center justify-center text-sm text-secundario">Sin posiciones recibidas todavía</div>
    {/if}

    <div class="absolute top-2.5 left-2.5 right-2.5 flex flex-wrap items-center justify-between gap-2 pointer-events-none z-10">
      <div class="pointer-events-auto flex flex-wrap items-center gap-2">
        {@render superpuesto?.()}
        <button
          type="button"
          class="h-11 px-3 text-xs cursor-pointer {mostrarEtiquetas ? 'rounded-lg font-semibold border border-accion bg-accion text-sobre-accion shadow-sm' : 'ctrl-mapa'}"
          aria-pressed={mostrarEtiquetas}
          onclick={() => (mostrarEtiquetas = !mostrarEtiquetas)}
          data-testid="toggle-etiquetas-mapa"
        >
          {mostrarEtiquetas ? 'Etiquetas: ON' : 'Etiquetas: OFF'}
        </button>
      </div>
      <div class="pointer-events-auto">{@render derecha?.()}</div>
    </div>

    {#if modo === 'topografico' && listo}
      <!-- Zoom, encuadre y vista Mapa/Satélite en esquina inferior derecha con botones consistentes. -->
      <div class="absolute bottom-3 right-3 z-10 flex flex-col items-end gap-1.5" data-testid="controles-mapa">
        {#if zonaActiva?.satelite}
          <div class="ctrl-mapa flex p-0.5 gap-0.5 text-xs" role="group" aria-label="Vista del mapa">
            {#each [['mapa', 'Mapa'], ['satelite', 'Satélite']] as [v, texto] (v)}
              <button
                type="button"
                class="h-11 px-3 rounded-md font-semibold cursor-pointer {vista === v ? 'bg-accion text-sobre-accion' : 'text-secundario hover:text-primario'}"
                aria-pressed={vista === v}
                onclick={() => vista !== v && cambiarVista()}
                data-testid="vista-{v}"
              >
                {texto}
              </button>
            {/each}
          </div>
        {/if}
        <button type="button" class="ctrl-mapa w-11 h-11 flex items-center justify-center text-lg cursor-pointer" aria-label="Acercar" onclick={() => mapa?.zoomIn()}>+</button>
        <button type="button" class="ctrl-mapa w-11 h-11 flex items-center justify-center text-lg cursor-pointer" aria-label="Alejar" onclick={() => mapa?.zoomOut()}>−</button>
        <button type="button" class="ctrl-mapa w-11 h-11 flex items-center justify-center cursor-pointer" aria-label="Encuadrar a todos" title="Encuadrar a todos" onclick={() => encuadrar(true)} data-testid="encuadrar">
          <svg class="w-5 h-5" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 7V3h4M13 3h4v4M17 13v4h-4M7 17H3v-4" />
          </svg>
        </button>
      </div>
    {/if}

    {#if antiguos}
      <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
    {/if}

    {#if seleccionando}
      <button
        type="button"
        class="absolute inset-0 z-10 cursor-crosshair bg-transparent border-0 p-0"
        aria-label="Toca el mapa para fijar la posición"
        onclick={manejarClicLienzo}
        data-testid="capa-seleccion-mapa"
      ></button>
      <div
        class="absolute top-14 left-1/2 -translate-x-1/2 z-20 px-3 py-2 rounded-xl bg-superficie border-2 border-accion shadow-lg flex items-center gap-3 text-xs font-bold text-primario"
        data-testid="aviso-seleccion-mapa"
      >
        <span>Toca un punto del mapa para fijar la posición</span>
        {#if oncancelarseleccion}
          <button
            type="button"
            class="px-2.5 py-1 rounded-md border border-fuerte bg-superficie-alt cursor-pointer"
            onclick={(e) => {
              e.stopPropagation();
              oncancelarseleccion();
            }}
          >
            Cancelar
          </button>
        {/if}
      </div>
    {/if}

    {#if proyeccion && marcadorHover}
      {@const [hx, hy] = posMarcador(marcadorHover)}
      <div
        class="absolute z-20 pointer-events-none -translate-x-1/2 -translate-y-full px-2.5 py-1.5 rounded-lg bg-superficie border border-fuerte shadow-md text-[11px] leading-tight whitespace-nowrap"
        style="left: {hx}px; top: {Math.max(36, hy - 14)}px"
        data-testid="hover-tarjeta-nodo"
      >
        <div class="flex items-center gap-1.5 font-bold text-primario">
          {#if marcadorHover.companiaColor}
            <span class="w-2 h-2 rounded-full shrink-0" style="background-color: {marcadorHover.companiaColor}"></span>
          {/if}
          <span class="font-mono">Nodo {marcadorHover.dispositivoId ?? marcadorHover.etiqueta}</span>
          {#if marcadorHover.companiaNombre}
            <span class="text-secundario font-normal">· {marcadorHover.companiaNombre}</span>
          {/if}
        </div>
        <div class="text-secundario {marcadorHover.caracterizado ? 'font-medium text-primario' : 'italic'}">
          {marcadorHover.caracterizado ? marcadorHover.nombre : 'Sin caracterizar'}
        </div>
      </div>
    {/if}

    <!-- Esquina inferior izquierda: área de notificaciones apilada sobre el box de diálogo de nodo/cuadrilla -->
    <div
      class="absolute bottom-3 left-3 z-20 flex flex-col items-start gap-2 pointer-events-none max-w-[min(22rem,calc(100%-5.5rem))]"
      data-testid="area-inferior-izquierda"
    >
      <div class="flex flex-col items-start gap-1.5 w-full empty:hidden" data-testid="area-notificaciones-mapa">
        {@render notificaciones?.()}
      </div>
      <div class="pointer-events-auto empty:hidden">
        {@render tarjeta?.()}
      </div>
    </div>
  </div>

  <div class="bg-superficie/95 border-t border-suave px-3 py-1.5 flex items-center justify-between gap-3 text-[11px] text-secundario whitespace-nowrap overflow-hidden">
    <div class="flex items-center gap-3 min-w-0 overflow-hidden">
      <span class="font-semibold text-primario" title={modo === 'topografico' ? 'Grilla UTM sobre el mapa offline de la zona' : 'Sin mapa de la zona: solo la grilla UTM'}>UTM {zona} · WGS-84</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block bg-ok"></span> OK</span>
      <span class="flex items-center gap-1">
        <svg class="w-2.5 h-2.5" viewBox="0 0 16 16" aria-hidden="true"><polygon points="8,2 15,14 1,14" fill="var(--color-estado-alerta-relleno)" /></svg> Inmóvil
      </span>
      <span class="flex items-center gap-1">
        <svg class="w-2.5 h-2.5" viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="3" width="10" height="10" transform="rotate(45 8 8)" fill="var(--color-estado-alerta-relleno)" /></svg> Térmica
      </span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block border-2 bg-ok border-alerta"></span> Batería</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block border border-dashed border-sin-reporte"></span> Sin reporte</span>
      {#if atribucion}
        <span class="truncate min-w-0" title={atribucion} data-testid="atribucion-mapa">{atribucion}</span>
      {/if}
    </div>
    {#if proyeccion}
      <div class="flex items-center gap-2 shrink-0">
        <span class="inline-block h-1.5 border-x border-b border-fuerte" style="width: {proyeccion.pasoPx}px"></span>
        <span>{textoPaso(proyeccion.paso)}</span>
      </div>
    {/if}
  </div>
</div>
