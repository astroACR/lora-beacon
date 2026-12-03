<script lang="ts">
  // Marcador de un bombero: mismas formas y colores que web/src/lib/map/Mapa.svelte (modo oscuro).
  // Lo único propio de la presentación es el latido: OK sutil y lento, inmóvil/térmica ámbar lento,
  // mayday fuerte y rápido (1 onda cada 0,7 s, bajo el máximo de 3 destellos/s); sin reporte y
  // cancelado por bombero van quietos.
  import type { EstadoDemo } from './datos-demo';

  interface Props {
    x: number;
    y: number;
    estado: EstadoDemo;
    /** Desfase del latido, en segundos, para que no laten todos a la vez. */
    desfase?: number;
    visible?: boolean;
    etiqueta?: string;
  }
  let { x, y, estado, desfase = 0, visible = true, etiqueta }: Props = $props();
</script>

<g transform="translate({x} {y})">
  <g class="cuerpo" class:oculto={!visible} style="--desfase: {-desfase}s">
    {#if estado === 'mayday'}
      <circle class="onda mayday" r="8" fill="none" stroke="var(--color-estado-mayday-relleno)" stroke-width="2.5" />
      <circle class="halo" r="15" fill="var(--color-estado-mayday-relleno)" fill-opacity="0.28" />
      <circle r="8" fill="var(--color-estado-mayday-relleno)" stroke="var(--color-fondo-superficie)" stroke-width="2" />
    {:else if estado === 'cancelado_bombero'}
      <circle r="8" fill="var(--color-fondo-superficie)" stroke="var(--color-estado-mayday-relleno)" stroke-width="2.5" stroke-dasharray="3 2" />
    {:else if estado === 'inmovil'}
      <circle class="onda inmovil" r="8" fill="none" stroke="var(--color-estado-alerta-relleno)" stroke-width="1.5" />
      <polygon points="0,-9 8,6 -8,6" fill="var(--color-estado-alerta-relleno)" stroke="var(--gris-950)" stroke-width="1.5" />
    {:else if estado === 'termica'}
      <circle class="onda inmovil" r="8" fill="none" stroke="var(--color-estado-alerta-relleno)" stroke-width="1.5" />
      <polygon points="0,-8 8,0 0,8 -8,0" fill="var(--color-estado-alerta-relleno)" stroke="var(--gris-950)" stroke-width="1.5" />
    {:else if estado === 'sin_reporte'}
      <circle r="7" fill="var(--color-fondo-superficie)" stroke="var(--color-estado-sin-reporte-trazo)" stroke-width="2" stroke-dasharray="3 2" />
    {:else}
      <circle class="onda ok" r="6.5" fill="none" stroke="var(--color-estado-ok-relleno)" stroke-width="1.2" />
      <circle r="6.5" fill="var(--color-estado-ok-relleno)" stroke="var(--color-fondo-superficie)" stroke-width="1.5" />
    {/if}
    {#if etiqueta}
      <text
        x="13"
        y="4"
        class="etiqueta"
        fill={estado === 'mayday' || estado === 'cancelado_bombero' ? 'var(--color-estado-mayday-texto)' : 'var(--color-texto-primario)'}
        font-weight={estado === 'mayday' ? 700 : 500}>{etiqueta}</text
      >
    {/if}
  </g>
</g>

<style>
  .cuerpo {
    transform-box: fill-box;
    transform-origin: center;
    transition:
      opacity 0.5s ease,
      transform 0.6s cubic-bezier(0.2, 0.9, 0.3, 1.3);
  }
  .cuerpo.oculto {
    opacity: 0;
    transform: scale(0.3);
  }
  .onda,
  .halo {
    transform-box: fill-box;
    transform-origin: center;
    animation-delay: var(--desfase);
  }
  .onda {
    animation: onda var(--dur) cubic-bezier(0.2, 0.6, 0.4, 1) infinite var(--desfase);
  }
  .onda.ok {
    --dur: 3.2s;
    --escala: 2.6;
    --o0: 0.5;
  }
  .onda.inmovil {
    --dur: 2.4s;
    --escala: 2.5;
    --o0: 0.75;
  }
  .onda.mayday {
    --dur: 0.7s;
    --escala: 4.2;
    --o0: 1;
  }
  .halo {
    animation: halo 0.7s ease-in-out infinite var(--desfase);
  }
  .etiqueta {
    font-family: var(--fuente-texto);
    font-size: 10px;
    paint-order: stroke;
    stroke: var(--mapa-fondo);
    stroke-width: 3px;
    stroke-linejoin: round;
  }
  @keyframes onda {
    0% {
      transform: scale(1);
      opacity: var(--o0);
    }
    100% {
      transform: scale(var(--escala));
      opacity: 0;
    }
  }
  @keyframes halo {
    0%,
    100% {
      transform: scale(0.85);
      fill-opacity: 0.22;
    }
    50% {
      transform: scale(1.3);
      fill-opacity: 0.42;
    }
  }
</style>
