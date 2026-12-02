<script lang="ts">
  // Escena 1: mapa topográfico inclinado (visto en diagonal) con los 12 beacons que se van contando y un
  // zoom ultralento y leve durante toda la escena. Al final, cada elemento (cada curva de nivel, las
  // quebradas, el cauce, cada beacon y cada línea de las listas) parpadea brevemente y se apaga por su
  // cuenta; el mayday es el último, y entonces aparece el nombre del proyecto.
  import { onMount } from 'svelte';
  import Beacon from '../lib/Beacon.svelte';
  import { topografia, MAPA_ANCHO, MAPA_ALTO } from '../lib/topografia';
  import { BEACONS, CUADRILLAS, DATOS_TECNICOS } from '../lib/datos-demo';

  let { onfin }: { onfin: () => void } = $props();

  const topo = topografia();
  const vista = `0 0 ${MAPA_ANCHO} ${MAPA_ALTO}`;

  // Tiempos en segundos desde que se monta la escena.
  const T = { beacons: 1.5, paso: 0.26, fin: 12 };
  // Ventanas de apagado: cada elemento elige su momento dentro de la suya.
  const azar = (desde: number, hasta: number) => desde + Math.random() * (hasta - desde);
  const salidaLineas = topo.lineas.map(() => azar(8.4, 10.9));
  const salidaQuebradas = topo.quebradas.map(() => azar(9.6, 10.8));
  const salidaCauce = 10.9;
  const salidaBeacons = BEACONS.map((b) => (b.estado === 'mayday' ? 11.3 : azar(9.9, 11.0)));
  const salidaListas = Array.from({ length: 16 }, () => azar(8.6, 10.6));

  // Inclinación del plano del mapa. Debe coincidir con el transform de .plano en el CSS.
  const INCLINACION = { perspectiva: 1400, rotX: 32, rotZ: -14, escala: 1.08 };

  // Desfases fijos para que los latidos no vayan sincronizados.
  const desfases = BEACONS.map((_, i) => (i * 0.37) % 3.2);

  let ancho = $state(0);
  let contados = $state(0);

  // Dónde cae cada beacon sobre el plano inclinado, en unidades del mapa: los marcadores se dibujan
  // encima y derechos, para que sus formas no se deformen con la perspectiva.
  const proyectados = $derived.by(() => {
    const k = ancho > 0 ? ancho / MAPA_ANCHO : 1;
    const P = INCLINACION.perspectiva / k;
    const z = (INCLINACION.rotZ * Math.PI) / 180;
    const x = (INCLINACION.rotX * Math.PI) / 180;
    const cx = MAPA_ANCHO / 2, cy = MAPA_ALTO / 2;
    return BEACONS.map((b) => {
      const vx = (b.x - cx) * INCLINACION.escala, vy = (b.y - cy) * INCLINACION.escala;
      const x1 = vx * Math.cos(z) - vy * Math.sin(z);
      const y1 = vx * Math.sin(z) + vy * Math.cos(z);
      const y2 = y1 * Math.cos(x);
      const z2 = y1 * Math.sin(x);
      const f = P / (P - z2);
      return { x: cx + x1 * f, y: cy + y2 * f };
    });
  });

  onMount(() => {
    const timers = BEACONS.map((_, i) => window.setTimeout(() => (contados = i + 1), (T.beacons + i * T.paso) * 1000));
    timers.push(window.setTimeout(onfin, T.fin * 1000));
    return () => timers.forEach(clearTimeout);
  });

  const dos = (n: number) => String(n).padStart(2, '0');
  const idsDe = (c: string) => BEACONS.filter((b) => b.cuadrilla === c).map((b) => b.id).join(' · ');
  const s = (t: number) => `${t.toFixed(2)}s`;
</script>

<section class="escena" aria-label="Intro: mapa con 12 beacons">
  <div class="banda">
    <aside class="lista izq">
      <div class="marca sale" style:--d={s(salidaListas[0])}>LoRa Beacon</div>
      {#each CUADRILLAS as c, i (c.id)}
        <div class="sale" style:--d={s(salidaListas[1 + i * 2])}>{c.id} · {c.nombre}</div>
        <div class="tenue sale" style:--d={s(salidaListas[2 + i * 2])}>{idsDe(c.id)}</div>
      {/each}
    </aside>

    <div class="mapa" bind:clientWidth={ancho}>
      <div class="zoom">
        <svg class="plano" viewBox={vista} preserveAspectRatio="xMidYMid meet" aria-hidden="true">
          {#each topo.lineas as l, i (i)}
            <path d={l.d} class="curva sale" class:maestra={l.maestra} style:--d={s(salidaLineas[i])} />
          {/each}
          {#each topo.quebradas as q, i (i)}
            <path d={q} class="quebrada sale" style:--d={s(salidaQuebradas[i])} />
          {/each}
          <path d={topo.cauce} class="cauce sale" style:--d={s(salidaCauce)} />
        </svg>

        <svg class="marcadores" viewBox={vista} preserveAspectRatio="xMidYMid meet" aria-hidden="true">
          {#each BEACONS as b, i (b.id)}
            <g class="sale" style:--d={s(salidaBeacons[i])}>
              <Beacon x={proyectados[i].x} y={proyectados[i].y} estado={b.estado} desfase={desfases[i]} visible={i < contados} />
            </g>
          {/each}
        </svg>
      </div>
    </div>

    <aside class="lista der">
      <div class="contador sale" style:--d={s(salidaListas[7])}>
        <span class="tenue">Contabilizados</span>
        <span class="numero">{dos(contados)}</span>
        <svg class="giro" viewBox="0 0 12 12" aria-hidden="true">
          <circle cx="6" cy="6" r="4.5" fill="none" stroke="currentColor" stroke-width="1.2" stroke-dasharray="2 1.6" />
        </svg>
      </div>
      {#each DATOS_TECNICOS as d, i (d)}<div class="tenue sale" style:--d={s(salidaListas[8 + i])}>{d}</div>{/each}
    </aside>
  </div>
</section>

<style>
  .escena {
    position: absolute;
    inset: 0;
    background: var(--esc-negro);
    overflow: hidden;
  }
  .banda {
    position: absolute;
    inset: 0;
    display: grid;
    grid-template-columns: 1fr min(60vw, 1180px) 1fr;
    align-items: center;
    padding: 0 6.5vw;
    gap: 2vw;
  }

  /* Apagado individual: un parpadeo breve y queda apagado. */
  .sale {
    animation: salida 0.5s linear var(--d) forwards;
  }
  @keyframes salida {
    0% {
      opacity: 1;
    }
    18% {
      opacity: 0.15;
    }
    34% {
      opacity: 1;
    }
    52% {
      opacity: 0;
    }
    70% {
      opacity: 0.6;
    }
    86%,
    100% {
      opacity: 0;
    }
  }

  /* Listas laterales: textura más que contenido, como en la referencia. */
  .lista {
    display: flex;
    flex-direction: column;
    gap: 0.25em;
    font-size: clamp(10px, 0.62vw, 13px);
    line-height: 1.45;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--esc-texto-tenue);
    white-space: nowrap;
    animation: aparecer 1.2s ease 0.5s both; /* la salida es por línea, con .sale */
  }
  .lista.der {
    align-items: flex-end;
    text-align: right;
  }
  .tenue {
    color: #444;
  }
  .marca {
    font-family: var(--fuente-marca);
    color: var(--gris-0);
    font-size: clamp(11px, 0.72vw, 15px);
    letter-spacing: 0.04em;
    margin-bottom: 2.6em;
  }
  .contador {
    display: flex;
    align-items: center;
    gap: 0.7em;
    margin-bottom: 2.6em;
    color: var(--gris-0);
  }
  .numero {
    font-variant-numeric: tabular-nums;
    font-weight: 700;
  }
  .giro {
    width: 1.1em;
    height: 1.1em;
    color: #777;
    animation: girar 2.4s linear infinite;
  }

  /* Mapa */
  .mapa {
    position: relative;
    aspect-ratio: 1000 / 560;
  }
  .zoom {
    position: absolute;
    inset: 0;
    animation: zoom 12s cubic-bezier(0.35, 0, 0.65, 1) forwards;
  }
  .plano,
  .marcadores {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    overflow: visible;
  }
  .plano {
    /* Visto en diagonal: debe coincidir con INCLINACION en el script. */
    transform: perspective(1400px) rotateX(32deg) rotateZ(-14deg) scale(1.08);
    transform-origin: center;
    /* Bordes que se funden con el negro, como el mapamundi de la referencia. */
    mask-image: radial-gradient(ellipse 58% 62% at 50% 50%, #000 45%, transparent 100%);
    animation: aparecer 1.8s ease both;
  }
  .curva {
    fill: none;
    stroke: var(--mapa-curva);
    stroke-width: 1;
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .curva.maestra {
    stroke: #34425a;
    stroke-width: 1.6;
  }
  .quebrada {
    fill: none;
    stroke: var(--mapa-quebrada);
    stroke-width: 1.6;
    stroke-dasharray: 6 4;
    opacity: 0.9;
  }
  .cauce {
    fill: none;
    stroke: var(--mapa-quebrada);
    stroke-width: 4.5;
    stroke-linecap: round;
    opacity: 0.85;
  }

  @keyframes zoom {
    from {
      transform: scale(1);
    }
    to {
      transform: scale(1.12);
    }
  }
  @keyframes aparecer {
    from {
      opacity: 0;
    }
  }
  @keyframes girar {
    to {
      transform: rotate(360deg);
    }
  }
</style>
