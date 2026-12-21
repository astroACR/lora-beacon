<script lang="ts">
  // Esquema de la malla: topología de referencia (14 nodos), con las mismas formas y colores de
  // web/src/lib/map/Mapa.svelte (modo oscuro):
  //   bombero = círculo verde (--color-estado-ok-relleno, o rojo si emite mayday)
  //   repetidor = cuadrado superficie con borde y rótulo azul "RF" (--color-accion-primaria)
  //   puesto de mando = rombo azul primario con rótulo "PM" (--color-accion-primaria)
  // El rojo queda reservado al mayday (D34).
  //
  // Modos:
  //   - 'portada': propagación continua (uso en EscenaPortada).
  //   - 'malla': latido normal con etiqueta de salto hacia el PM.
  // En ambos, solo repetidores y PM retransmiten: los wearables van en CLIENT_MUTE (D98), así que
  // un bombero recibe paquetes de otros pero no los reenvía.
  //   - 'repetidor': barrera de quebrada que bloquea el enlace directo; el paquete sube al RF y llega al PM.
  //   - 'mayday': el bombero 7 emite mayday directo al PM con ACK de vuelta + difusión de respaldo (D28).
  import { onMount } from 'svelte';

  export type ModoMalla = 'portada' | 'malla' | 'repetidor' | 'mayday';

  interface Props {
    modo?: ModoMalla;
    centrado?: boolean;
  }
  let { modo = 'portada', centrado = false }: Props = $props();

  type Rol = 'bombero' | 'repetidor' | 'mando';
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
  const ORIGENES = [7, 6, 8, 3, 9]; // bomberos con un repetidor o el PM al alcance (D98)
  const LIMITE_SALTOS = 3;
  const PASO = 1400; // ms entre saltos
  const VUELO = 1200; // ms que tarda un paquete en recorrer un enlace
  const ONDA = 1400; // ms que dura la onda de recepción
  const CICLO = 9000;

  const vecinos = NODOS.map((_, i) => ENLACES.flatMap(([a, b]) => (a === i ? [b] : b === i ? [a] : [])));

  interface Envio {
    de: number;
    a: number;
    inicio: number;
    duracion: number;
    tipo: 'normal' | 'mayday' | 'respaldo' | 'ack' | 'repetidor';
  }

  interface Plan {
    origen: number;
    salto: number[];
    envios: Envio[];
    cicloMs: number;
  }

  function planificarInundacion(origen: number): Plan {
    const salto = NODOS.map(() => -1);
    salto[origen] = 0;
    let frente = [origen];
    const envios: Envio[] = [];
    for (let h = 0; h < LIMITE_SALTOS && frente.length; h++) {
      const siguiente: number[] = [];
      for (const u of frente) {
        for (const v of vecinos[u]) {
          if (salto[v] === -1 || salto[v] === h + 1) {
            envios.push({ de: u, a: v, inicio: h * PASO, duracion: VUELO, tipo: 'normal' });
            if (salto[v] === -1) {
              salto[v] = h + 1;
              if (NODOS[v].rol !== 'bombero') siguiente.push(v); // D98: el wearable no retransmite
            }
          }
        }
      }
      frente = siguiente;
    }
    return { origen, salto, envios, cicloMs: CICLO };
  }

  // Modo 'repetidor': bombero 9 (tras quebrada) sube al repetidor 11 (en altura) y baja al PM 13.
  const PLAN_REPETIDOR: Plan = {
    origen: 9,
    salto: NODOS.map((_, i) => (i === 9 ? 0 : i === 11 ? 1 : i === 13 ? 2 : -1)),
    envios: [
      { de: 9, a: 11, inicio: 350, duracion: 1350, tipo: 'repetidor' },
      { de: 11, a: 13, inicio: 1950, duracion: 1350, tipo: 'repetidor' },
    ],
    cicloMs: 5600,
  };

  // Modo 'mayday': bombero 7 envía directo al gateway via repetidor 10 -> PM 13, PM devuelve ACK
  // (13 -> 10 -> 7), y en paralelo se difunde copia de respaldo en el canal privado (D28).
  const PLAN_MAYDAY: Plan = {
    origen: 7,
    salto: NODOS.map((_, i) => {
      if (i === 7) return 0;
      if (i === 10 || i === 4 || i === 5) return 1;
      if (i === 13 || i === 8) return 2;
      return -1;
    }),
    envios: [
      // Ruta directa prioritaria (7 -> 10 -> 13)
      { de: 7, a: 10, inicio: 150, duracion: 1050, tipo: 'mayday' },
      { de: 10, a: 13, inicio: 1300, duracion: 1050, tipo: 'mayday' },
      // Difusión de respaldo (D28): los wearables vecinos la oyen pero no la reenvían (D98);
      // solo el repetidor 10 la retransmite.
      { de: 7, a: 4, inicio: 750, duracion: 1100, tipo: 'respaldo' },
      { de: 7, a: 5, inicio: 750, duracion: 1100, tipo: 'respaldo' },
      { de: 10, a: 8, inicio: 2000, duracion: 1100, tipo: 'respaldo' },
      // Confirmacion del servidor (D99, D111) desde el gateway/PM de vuelta al bombero 7
      { de: 13, a: 10, inicio: 3250, duracion: 950, tipo: 'ack' },
      { de: 10, a: 7, inicio: 4300, duracion: 950, tipo: 'ack' },
    ],
    cicloMs: 6800,
  };

  const PLANES_INUNDACION = ORIGENES.map(planificarInundacion);

  // ---------- geometría según el espacio disponible ----------
  let W = $state(0);
  let H = $state(0);
  const xs = NODOS.map((n) => n.x), ys = NODOS.map((n) => n.y);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];

  const u = $derived(Math.min(W, H) / (centrado ? 34 : 40));
  // En portada el PM sube un poco para despejar el titular; centrado usa su proporción natural.
  const pos = $derived(
    NODOS.map((n) => ({
      x: W * 0.1 + ((n.x - x0) / (x1 - x0)) * W * 0.8,
      y: H * 0.1 + (!centrado && n.rol === 'mando' ? 0.3 : (n.y - y0) / (y1 - y0)) * H * 0.8,
    })),
  );

  // ---------- reloj ----------
  let t = $state(0);
  let ciclo = $state(0);

  const plan = $derived.by(() => {
    if (modo === 'repetidor') return PLAN_REPETIDOR;
    if (modo === 'mayday') return PLAN_MAYDAY;
    return PLANES_INUNDACION[ciclo % PLANES_INUNDACION.length];
  });

  onMount(() => {
    const t0 = performance.now();
    let raf = 0;
    const bucle = (ahora: number) => {
      const total = Math.max(0, ahora - t0);
      const dur = modo === 'repetidor' ? PLAN_REPETIDOR.cicloMs : modo === 'mayday' ? PLAN_MAYDAY.cicloMs : CICLO;
      ciclo = Math.floor(total / dur);
      t = total % dur;
      raf = requestAnimationFrame(bucle);
    };
    raf = requestAnimationFrame(bucle);
    return () => cancelAnimationFrame(raf);
  });

  function recepcion(i: number): number {
    const h = plan.salto[i];
    if (h < 0) return -1;
    if (modo === 'repetidor') {
      const llegada = h === 0 ? 0 : h === 1 ? 1700 : 3300;
      const p = (t - llegada) / ONDA;
      return p >= 0 && p <= 1 ? p : -1;
    }
    if (modo === 'mayday') {
      const llegada = h === 0 ? 0 : i === 10 ? 1200 : i === 13 ? 2350 : (h - 1) * 1250 + 1750;
      const p = (t - llegada) / ONDA;
      return p >= 0 && p <= 1 ? p : -1;
    }
    const llegada = h === 0 ? 0 : (h - 1) * PASO + VUELO;
    const p = (t - llegada) / ONDA;
    return p >= 0 && p <= 1 ? p : -1;
  }

  // Coordenadas para la barrera de quebrada en modo 'repetidor' (entre bombero 9 y PM 13).
  const quebrada = $derived.by(() => {
    const p9 = pos[9], p13 = pos[13];
    const mx = (p9.x + p13.x) / 2, my = (p9.y + p13.y) / 2;
    return {
      d: `M ${mx - u * 4.5} ${my + u * 2.5} Q ${mx} ${my - u * 0.5} ${mx + u * 4.5} ${my - u * 3.8}`,
      mx,
      my,
      p9,
      p13,
    };
  });
</script>

<div class="contenedor" bind:clientWidth={W} bind:clientHeight={H}>
  {#if W > 0 && H > 0}
    <svg viewBox="0 0 {W} {H}" class="malla" aria-hidden="true" style:--u="{u}px">
      {#each ENLACES as [a, b] (`${a}-${b}`)}
        <line
          x1={pos[a].x}
          y1={pos[a].y}
          x2={pos[b].x}
          y2={pos[b].y}
          class="enlace"
          class:enlace-tenue={modo === 'repetidor' && !(a === 9 && b === 11) && !(a === 11 && b === 9) && !(a === 11 && b === 13) && !(a === 13 && b === 11)}
        />
      {/each}

      {#if modo === 'repetidor'}
        <!-- Enlace directo bloqueado por relieve entre bombero 9 y PM 13 -->
        <line x1={quebrada.p9.x} y1={quebrada.p9.y} x2={quebrada.p13.x} y2={quebrada.p13.y} class="bloqueado" />
        <path d={quebrada.d} class="quebrada-curva" />
        <g transform="translate({quebrada.mx}, {quebrada.my})">
          <circle r={u * 0.68} class="corte-fondo" />
          <path d="M {-u * 0.28} {-u * 0.28} L {u * 0.28} {u * 0.28} M {u * 0.28} {-u * 0.28} L {-u * 0.28} {u * 0.28}" class="corte-x" />
        </g>
        <text x={quebrada.mx + u * 1.1} y={quebrada.my + u * 1.4} class="nota-quebrada">Quebrada sin línea de vista</text>
      {/if}

      {#each plan.envios as e, idx (`${modo}-${plan.origen}-${e.de}-${e.a}-${idx}`)}
        {@const p = (t - e.inicio) / e.duracion}
        {#if p >= 0 && p <= 1}
          {@const A = pos[e.de]}
          {@const B = pos[e.a]}
          {@const px = A.x + (B.x - A.x) * p}
          {@const py = A.y + (B.y - A.y) * p}
          <line x1={A.x} y1={A.y} x2={px} y2={py} class="rastro rastro-{e.tipo}" />
          <circle cx={px} cy={py} r={u * (e.tipo === 'mayday' ? 0.38 : 0.3)} class="paquete paquete-{e.tipo}" />
          {#if e.tipo === 'ack'}
            <text x={px} y={py - u * 0.65} class="etiq-ack">ACK</text>
          {/if}
        {/if}
      {/each}

      {#each NODOS as n, i (i)}
        {@const c = pos[i]}
        {@const p = recepcion(i)}
        {@const esOrigenMayday = modo === 'mayday' && i === plan.origen}
        {#if p >= 0}
          <circle
            cx={c.x}
            cy={c.y}
            r={u * (n.rol === 'mando' ? 1.6 + p * 2.4 : 1.1 + p * 1.4)}
            class="onda"
            class:onda-mando={n.rol === 'mando' && modo !== 'mayday'}
            class:onda-mayday={modo === 'mayday' && (esOrigenMayday || n.rol === 'mando')}
            style:opacity={1 - p}
          />
        {/if}
        {#if n.rol === 'bombero'}
          <circle cx={c.x} cy={c.y} r={u} class="bombero" class:bombero-mayday={esOrigenMayday} />
          {#if modo === 'malla' && plan.salto[i] > 0}
            <text x={c.x} y={c.y - u * 1.35} class="salto-badge">{plan.salto[i]}° salto</text>
          {/if}
        {:else if n.rol === 'repetidor'}
          <rect
            x={c.x - u}
            y={c.y - u}
            width={u * 2}
            height={u * 2}
            rx={u * 0.36}
            class="repetidor"
            class:repetidor-activo={modo === 'repetidor' && i === 11}
          />
          <text x={c.x} y={c.y + u * 0.27} class="rotulo rotulo-rf">RF</text>
          {#if modo === 'repetidor' && i === 11}
            <text x={c.x} y={c.y - u * 1.45} class="salto-badge">Antena en altura</text>
          {/if}
        {:else}
          {@const r = u * 1.6}
          <polygon points="{c.x},{c.y - r} {c.x + r},{c.y} {c.x},{c.y + r} {c.x - r},{c.y}" class="mando" />
          <text x={c.x} y={c.y + u * 0.27} class="rotulo rotulo-pm">PM</text>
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
    transition: opacity 0.3s ease;
  }
  .enlace-tenue {
    opacity: 0.28;
  }
  .bloqueado {
    stroke: var(--ambar-300);
    stroke-width: calc(var(--u) * 0.11);
    stroke-dasharray: calc(var(--u) * 0.25) calc(var(--u) * 0.35);
    opacity: 0.45;
  }
  .quebrada-curva {
    fill: none;
    stroke: var(--ambar-300);
    stroke-width: calc(var(--u) * 0.18);
    stroke-dasharray: calc(var(--u) * 0.6) calc(var(--u) * 0.35);
    opacity: 0.85;
  }
  .corte-fondo {
    fill: var(--esc-negro);
    stroke: var(--ambar-300);
    stroke-width: calc(var(--u) * 0.1);
  }
  .corte-x {
    stroke: var(--ambar-300);
    stroke-width: calc(var(--u) * 0.14);
    stroke-linecap: round;
  }
  .nota-quebrada {
    fill: var(--ambar-300);
    font-family: var(--fuente-texto);
    font-size: calc(var(--u) * 0.72);
    font-weight: 700;
  }

  .rastro {
    stroke: var(--gris-0);
    stroke-width: calc(var(--u) * 0.13);
    stroke-linecap: round;
    opacity: 0.82;
  }
  .rastro-repetidor {
    stroke: var(--azul-300);
    stroke-width: calc(var(--u) * 0.16);
  }
  .rastro-mayday {
    stroke: var(--color-estado-mayday-relleno);
    stroke-width: calc(var(--u) * 0.18);
    opacity: 0.95;
  }
  .rastro-respaldo {
    stroke: var(--color-estado-mayday-relleno);
    stroke-width: calc(var(--u) * 0.11);
    opacity: 0.55;
  }
  .rastro-ack {
    stroke: var(--verde-300);
    stroke-width: calc(var(--u) * 0.16);
  }

  .paquete {
    fill: var(--gris-0);
  }
  .paquete-repetidor {
    fill: var(--azul-300);
  }
  .paquete-mayday {
    fill: var(--color-estado-mayday-relleno);
  }
  .paquete-respaldo {
    fill: var(--rojo-alarma-300);
  }
  .paquete-ack {
    fill: var(--verde-300);
  }
  .etiq-ack {
    fill: var(--verde-300);
    font-family: var(--fuente-texto);
    font-size: calc(var(--u) * 0.65);
    font-weight: 700;
    text-anchor: middle;
  }

  .onda {
    fill: none;
    stroke: var(--gris-0);
    stroke-width: calc(var(--u) * 0.11);
  }
  .onda-mando {
    stroke: var(--color-accion-primaria);
    stroke-width: calc(var(--u) * 0.16);
  }
  .onda-mayday {
    stroke: var(--color-estado-mayday-relleno);
    stroke-width: calc(var(--u) * 0.18);
  }

  .bombero {
    fill: var(--color-estado-ok-relleno);
    stroke: var(--gris-950);
    stroke-width: calc(var(--u) * 0.11);
  }
  .bombero-mayday {
    fill: var(--color-estado-mayday-relleno);
    stroke: var(--gris-0);
    stroke-width: calc(var(--u) * 0.14);
  }
  .repetidor {
    fill: var(--color-fondo-superficie);
    stroke: var(--color-accion-primaria);
    stroke-width: calc(var(--u) * 0.12);
  }
  .repetidor-activo {
    stroke-width: calc(var(--u) * 0.18);
    filter: drop-shadow(0 0 8px rgba(138, 180, 248, 0.55));
  }
  .mando {
    fill: var(--color-accion-primaria);
    stroke: var(--color-fondo-superficie);
    stroke-width: calc(var(--u) * 0.12);
  }
  .rotulo {
    font-family: var(--fuente-texto);
    font-weight: 700;
    font-size: calc(var(--u) * 0.75);
    text-anchor: middle;
  }
  .rotulo-rf {
    fill: var(--color-accion-primaria);
  }
  .rotulo-pm {
    fill: var(--color-accion-sobre-primaria);
  }
  .salto-badge {
    fill: var(--gris-300);
    font-family: var(--fuente-texto);
    font-size: calc(var(--u) * 0.62);
    font-weight: 700;
    text-anchor: middle;
  }
</style>
