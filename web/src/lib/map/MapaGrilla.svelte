<script lang="ts" module>
  import type { EstadoBombero, Utm } from '../api/tipos';

  export interface Marcador {
    clave: string;
    clase: 'bombero' | 'no_identificado' | 'sin_enlazar' | 'repetidor' | 'gateway';
    estado: EstadoBombero | 'no_identificado';
    etiqueta: string;
    utm: Utm;
  }
</script>

<script lang="ts">
  // Mapa provisional de P4 (SW-UI-04, D36): solo la grilla UTM WGS-84, sin teselas. Marcadores por
  // forma, como los íconos de la lista: nunca solo por color. El PM es la posición del gateway
  // (D46). MapLibre + PMTiles y los rastros (T_rastro) llegan en P6. Tocar un marcador abre su tarjeta.
  import type { Snippet } from 'svelte';
  import { calcularVista, textoPaso } from './geometria';

  interface Props {
    marcadores: Marcador[];
    zona: string; // "19H"
    enfocado: string | null;
    onenfocar: (clave: string | null) => void;
    antiguos: boolean;
    superpuesto?: Snippet; // rótulos sobre el mapa (DATOS SIMULADOS)
    derecha?: Snippet; // controles arriba a la derecha (rastro y rotación)
    tarjeta?: Snippet; // tarjeta de inspección
  }
  let { marcadores, zona, enfocado, onenfocar, antiguos, superpuesto, derecha, tarjeta }: Props = $props();

  let ancho = $state(0);
  let alto = $state(0);
  const vista = $derived(calcularVista(marcadores.map((m) => m.utm), ancho, alto));

  // Área de toque de cada marcador (px de radio): con guantes, más grande que la forma. Los rótulos no
  // reciben toques, para que el nombre de un vecino cercano no tape el marcador (hallazgo de P5).
  const RADIO_TOQUE = 14;

  // Orden de dibujo: infraestructura abajo, el mayday arriba de todo.
  const PESO: Record<Marcador['estado'], number> = {
    ok: 1,
    bateria_baja: 2,
    sin_reporte: 2,
    no_identificado: 2,
    termica: 3,
    inmovil: 3,
    cancelado_bombero: 4,
    mayday: 5,
  };
  const ordenados = $derived(
    [...marcadores].sort((a, b) => (a.clase === 'repetidor' || a.clase === 'gateway' ? 0 : PESO[a.estado]) - (b.clase === 'repetidor' || b.clase === 'gateway' ? 0 : PESO[b.estado])),
  );

  function destacado(m: Marcador): boolean {
    return m.estado === 'mayday' || m.estado === 'cancelado_bombero' || m.estado === 'inmovil' || m.estado === 'termica' || m.estado === 'bateria_baja';
  }

  function tecla(e: KeyboardEvent, clave: string): void {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onenfocar(clave);
    }
  }
</script>

<div class="relative flex-1 min-h-[240px] m-2.5 rounded-xl border border-suave overflow-hidden flex flex-col bg-mapa-fondo" data-testid="mapa">
  <div class="relative flex-1 min-h-0" bind:clientWidth={ancho} bind:clientHeight={alto}>
    <svg class="absolute inset-0" width={ancho} height={alto} role="img" aria-label="Mapa provisional con grilla UTM">
      {#if vista}
        {#each vista.lineasE as e (e)}
          <line x1={vista.x(e)} y1="0" x2={vista.x(e)} y2={alto} stroke="var(--mapa-grilla)" stroke-width="1" />
          <text x={vista.x(e) + 4} y={alto - 6} fill="var(--color-texto-secundario)" font-size="9" font-weight="600">{e}E</text>
        {/each}
        {#each vista.lineasN as n (n)}
          <line x1="0" y1={vista.y(n)} x2={ancho} y2={vista.y(n)} stroke="var(--mapa-grilla)" stroke-width="1" />
          <text x="6" y={vista.y(n) - 4} fill="var(--color-texto-secundario)" font-size="9" font-weight="600">{n}N</text>
        {/each}

        {#each ordenados as m (m.clave)}
          {@const x = vista.x(m.utm.este)}
          {@const y = vista.y(m.utm.norte)}
          <g
            transform="translate({x}, {y})"
            class="cursor-pointer outline-none"
            role="button"
            tabindex="0"
            aria-label={m.etiqueta}
            onclick={() => onenfocar(m.clave)}
            onkeydown={(e) => tecla(e, m.clave)}
            data-marcador={m.clave}
            data-forma={m.clase === 'repetidor' || m.clase === 'gateway' ? m.clase : m.estado}
          >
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
            {:else if m.estado === 'termica'}
              <polygon points="0,-8 8,0 0,8 -8,0" fill="var(--color-estado-alerta-relleno)" stroke="var(--gris-950)" stroke-width="1.5" />
            {:else if m.estado === 'bateria_baja'}
              <circle r="6.5" fill="var(--color-estado-ok-relleno)" stroke="var(--color-estado-alerta-relleno)" stroke-width="3" />
            {:else if m.estado === 'no_identificado'}
              <rect x="-8" y="-8" width="16" height="16" rx="3" fill="var(--color-fondo-superficie)" stroke="var(--color-borde-fuerte)" stroke-width="2" />
              <text y="4" text-anchor="middle" font-size="11" font-weight="700" fill="var(--color-texto-primario)">?</text>
            {:else}
              <circle r="6.5" fill="var(--color-estado-ok-relleno)" stroke="var(--color-fondo-superficie)" stroke-width="1.5" />
            {/if}
            <text
              y={m.clase === 'gateway' || m.clase === 'repetidor' ? 24 : -12}
              text-anchor="middle"
              font-size="10"
              font-weight={destacado(m) ? 700 : 600}
              fill={m.estado === 'mayday' || m.estado === 'cancelado_bombero' ? 'var(--color-estado-mayday-texto)' : 'var(--color-texto-primario)'}
              stroke="var(--mapa-fondo)"
              stroke-width="3"
              paint-order="stroke"
              pointer-events="none"
            >
              {m.etiqueta}
            </text>
          </g>
        {/each}
      {/if}
    </svg>

    {#if !vista && ancho > 0}
      <div class="absolute inset-0 flex items-center justify-center text-sm text-secundario">Sin posiciones recibidas todavía</div>
    {/if}

    <div class="absolute top-2.5 left-2.5 right-2.5 flex flex-wrap items-center justify-between gap-2 pointer-events-none">
      <div class="pointer-events-auto">{@render superpuesto?.()}</div>
      <div class="pointer-events-auto">{@render derecha?.()}</div>
    </div>

    {#if antiguos}
      <div class="datos-antiguos absolute inset-0 pointer-events-none" aria-hidden="true"></div>
    {/if}

    {@render tarjeta?.()}
  </div>

  <div class="bg-superficie/95 border-t border-suave px-3 py-1.5 flex items-center justify-between gap-3 text-[11px] text-secundario whitespace-nowrap overflow-hidden">
    <div class="flex items-center gap-3 min-w-0 overflow-hidden">
      <span class="font-semibold text-primario" title="Mapa provisional: solo la grilla UTM, sin teselas (P6)">UTM {zona} · WGS-84</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block bg-ok"></span> OK</span>
      <span class="flex items-center gap-1">
        <svg class="w-2.5 h-2.5" viewBox="0 0 16 16" aria-hidden="true"><polygon points="8,2 15,14 1,14" fill="var(--color-estado-alerta-relleno)" /></svg> Inmóvil
      </span>
      <span class="flex items-center gap-1">
        <svg class="w-2.5 h-2.5" viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="3" width="10" height="10" transform="rotate(45 8 8)" fill="var(--color-estado-alerta-relleno)" /></svg> Térmica
      </span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block border-2 bg-ok border-alerta"></span> Batería</span>
      <span class="flex items-center gap-1"><span class="w-2.5 h-2.5 rounded-full inline-block border border-dashed border-sin-reporte"></span> Sin reporte</span>
    </div>
    {#if vista}
      <div class="flex items-center gap-2 shrink-0">
        <span class="inline-block h-1.5 border-x border-b border-fuerte" style="width: {vista.pasoPx}px"></span>
        <span>{textoPaso(vista.paso)}</span>
      </div>
    {/if}
  </div>
</div>
