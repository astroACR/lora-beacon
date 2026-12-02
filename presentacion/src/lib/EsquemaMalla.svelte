<script lang="ts">
  // Esquema de la malla: la topología del esquema de referencia (14 nodos), con formas distintas por rol
  // para no confundirlas con estados: bombero = círculo verde, repetidor = cuadrado azul "RF",
  // centro de mando = rombo rojo institucional "PM".
  // Se estira para llenar el espacio que le den (las posiciones se reparten; las formas no se deforman).
  // Animación: un mensaje nace en un bombero y se propaga por inundación, salto a salto, con un
  // máximo de 3 saltos (así reenvía Meshtastic), hasta llegar al puesto de mando. Cada ciclo parte
  // desde otro bombero.
  import { onMount } from 'svelte';

  type Rol = 'bombero' | 'repetidor' | 'mando';
  // Coordenadas tomadas del esquema de referencia; solo importan sus proporciones.
  const NODOS: { x: number; y: number; rol: Rol }[] = [
    { x: 460, y: 312, rol: 'bombero' }, // 0
    { x: 910, y: 305, rol: 'bombero' }, // 1
    { x: 1320, y: 240, rol: 'bombero' }, // 2
    { x: 1622, y: 310, rol: 'bombero' }, // 3
    { x: 648, y: 505, rol: 'bombero' }, // 4
    { x: 290, y: 604, rol: 'bombero' }, // 5
    { x: 1710, y: 625, rol: 'bombero' }, // 6
    { x: 478, y: 898, rol: 'bombero' }, // 7
    { x: 882, y: 936, rol: 'bombero' }, // 8
    { x: 1568, y: 884, rol: 'bombero' }, // 9
    { x: 808, y: 690, rol: 'repetidor' }, // 10
    { x: 1318, y: 532, rol: 'repetidor' }, // 11
    { x: 1205, y: 865, rol: 'repetidor' }, // 12
    { x: 1018, y: 548, rol: 'mando' }, // 13
  ];
  const ENLACES: [number, number][] = [
    [0, 1], [0, 4], [0, 5], [1, 2], [1, 4], [1, 13], [1, 11], [2, 3], [2, 11], [2, 13], [3, 11], [3, 6],
    [4, 13], [4, 10], [4, 7], [5, 7], [10, 13], [10, 7], [10, 8], [13, 11], [11, 6], [11, 12], [11, 9], [12, 9],
  ];
  const ORIGENES = [7, 6, 5, 8, 3, 0, 9];
  const LIMITE_SALTOS = 3;
  const PASO = 1400; // ms entre saltos
  const VUELO = 1200; // ms que tarda un paquete en recorrer un enlace
  const ONDA = 1400; // ms que dura la onda de recepción
  const CICLO = 9000;

  const vecinos = NODOS.map((_, i) => ENLACES.flatMap(([a, b]) => (a === i ? [b] : b === i ? [a] : [])));

  interface Plan {
    origen: number;
    salto: number[]; // salto en que cada nodo recibe (-1: no recibe)
    envios: { de: number; a: number; inicio: number }[];
  }

  function planificar(origen: number): Plan {
    const salto = NODOS.map(() => -1);
    salto[origen] = 0;
    let frente = [origen];
    const envios: Plan['envios'] = [];
    for (let h = 0; h < LIMITE_SALTOS && frente.length; h++) {
      const siguiente: number[] = [];
      for (const u of frente) {
        for (const v of vecinos[u]) {
          if (salto[v] === -1 || salto[v] === h + 1) {
            envios.push({ de: u, a: v, inicio: h * PASO });
            if (salto[v] === -1) {
              salto[v] = h + 1;
              siguiente.push(v);
            }
          }
        }
      }
      frente = siguiente;
    }
    return { origen, salto, envios };
  }
  const PLANES = ORIGENES.map(planificar);

  // ---------- geometría según el espacio disponible ----------
  let W = $state(0);
  let H = $state(0);
  const xs = NODOS.map((n) => n.x), ys = NODOS.map((n) => n.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];

  const u = $derived(Math.min(W, H) / 40); // unidad de tamaño: radio de un bombero
  // El puesto de mando sube respecto del esquema original para que el titular de la portada no lo tape.
  const Y_MANDO = 0.3;
  const pos = $derived(
    NODOS.map((n) => ({
      x: W * 0.1 + ((n.x - x0) / (x1 - x0)) * W * 0.8,
      y: H * 0.1 + (n.rol === 'mando' ? Y_MANDO : (n.y - y0) / (y1 - y0)) * H * 0.8,
    })),
  );

  // ---------- reloj ----------
  let t = $state(0);
  let ciclo = $state(0);
  const plan = $derived(PLANES[ciclo % PLANES.length]);

  onMount(() => {
    const t0 = performance.now();
    let raf = 0;
    const bucle = (ahora: number) => {
      // El primer cuadro de requestAnimationFrame puede traer una marca anterior a t0.
      const total = Math.max(0, ahora - t0);
      ciclo = Math.floor(total / CICLO);
      t = total % CICLO;
      raf = requestAnimationFrame(bucle);
    };
    raf = requestAnimationFrame(bucle);
    return () => cancelAnimationFrame(raf);
  });

  // Progreso 0..1 de la onda de recepción de un nodo (-1 si no corresponde).
  function recepcion(i: number): number {
    const h = plan.salto[i];
    if (h < 0) return -1;
    const llegada = h === 0 ? 0 : (h - 1) * PASO + VUELO;
    const p = (t - llegada) / ONDA;
    return p >= 0 && p <= 1 ? p : -1;
  }
</script>

<div class="contenedor" bind:clientWidth={W} bind:clientHeight={H}>
  {#if W > 0 && H > 0}
    <svg viewBox="0 0 {W} {H}" class="malla" aria-hidden="true" style:--u="{u}px">
      {#each ENLACES as [a, b] (`${a}-${b}`)}
        <line x1={pos[a].x} y1={pos[a].y} x2={pos[b].x} y2={pos[b].y} class="enlace" />
      {/each}

      {#each plan.envios as e (`${plan.origen}-${e.de}-${e.a}`)}
        {@const p = (t - e.inicio) / VUELO}
        {#if p >= 0 && p <= 1}
          {@const A = pos[e.de]}
          {@const B = pos[e.a]}
          <line x1={A.x} y1={A.y} x2={A.x + (B.x - A.x) * p} y2={A.y + (B.y - A.y) * p} class="rastro" />
          <circle cx={A.x + (B.x - A.x) * p} cy={A.y + (B.y - A.y) * p} r={u * 0.3} class="paquete" />
        {/if}
      {/each}

      {#each NODOS as n, i (i)}
        {@const c = pos[i]}
        {@const p = recepcion(i)}
        {#if p >= 0}
          <circle
            cx={c.x}
            cy={c.y}
            r={u * (n.rol === 'mando' ? 1.6 + p * 2.4 : 1.1 + p * 1.4)}
            class="onda"
            class:onda-mando={n.rol === 'mando'}
            style:opacity={1 - p}
          />
        {/if}
        {#if n.rol === 'bombero'}
          <circle cx={c.x} cy={c.y} r={u} class="bombero" />
        {:else if n.rol === 'repetidor'}
          <rect x={c.x - u} y={c.y - u} width={u * 2} height={u * 2} rx={u * 0.36} class="repetidor" />
          <text x={c.x} y={c.y + u * 0.27} class="rotulo">RF</text>
        {:else}
          {@const r = u * 1.6}
          <polygon points="{c.x},{c.y - r} {c.x + r},{c.y} {c.x},{c.y + r} {c.x - r},{c.y}" class="mando" />
          <text x={c.x} y={c.y + u * 0.27} class="rotulo">PM</text>
        {/if}
      {/each}
    </svg>
  {/if}
</div>

<style>
  .contenedor {
    width: 100%;
    height: 100%;
  }
  .malla {
    display: block;
    width: 100%;
    height: 100%;
    overflow: visible;
  }
  .enlace {
    stroke: var(--gris-500);
    stroke-width: calc(var(--u) * 0.11);
    stroke-dasharray: calc(var(--u) * 0.36) calc(var(--u) * 0.27);
  }
  .rastro {
    stroke: var(--gris-0);
    stroke-width: calc(var(--u) * 0.13);
    stroke-linecap: round;
    opacity: 0.8;
  }
  .paquete {
    fill: var(--gris-0);
  }
  .onda {
    fill: none;
    stroke: var(--gris-0);
    stroke-width: calc(var(--u) * 0.11);
  }
  .onda-mando {
    stroke: var(--rojo-institucional-300);
    stroke-width: calc(var(--u) * 0.16);
  }
  .bombero {
    fill: var(--verde-300);
    stroke: var(--gris-950);
    stroke-width: calc(var(--u) * 0.11);
  }
  .repetidor {
    fill: var(--azul-600);
    stroke: var(--azul-300);
    stroke-width: calc(var(--u) * 0.11);
  }
  .mando {
    fill: var(--rojo-institucional-600);
    stroke: var(--rojo-institucional-300);
    stroke-width: calc(var(--u) * 0.11);
  }
  .rotulo {
    fill: var(--gris-0);
    font-family: var(--fuente-texto);
    font-weight: 700;
    font-size: calc(var(--u) * 0.75);
    text-anchor: middle;
  }
</style>
