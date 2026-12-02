<script lang="ts">
  // Escena 3: portada. Distribución de la referencia (cinta superior, logo, índice, botón arriba a la
  // derecha, titular abajo a la izquierda), con el adelanto de la interfaz del CI en el lugar del globo
  // y el esquema de la malla en la mitad izquierda. El índice, "Comenzar" y las píldoras llevan a
  // cada sección.
  import AdelantoCI from '../lib/AdelantoCI.svelte';
  import EsquemaMalla from '../lib/EsquemaMalla.svelte';
  import { INDICE } from '../lib/secciones';

  let { onir }: { onir: (seccion: number) => void } = $props();
  const iSoftware = INDICE.indexOf('El software');
  const iDispositivo = INDICE.indexOf('El dispositivo');

  let anchoAdelanto = $state(0);
  const escala = $derived(anchoAdelanto / 1280);
</script>

<section class="portada" aria-label="Portada">
  <div class="malla"><EsquemaMalla /></div>

  <header class="cinta">
    <span>Proyecto de título · UNAB · 2026–2027</span>
    <span>V1 Forestal &nbsp;|&nbsp; V2 Estructural &nbsp;|&nbsp; V3 Búsqueda RIT</span>
  </header>

  <div class="logo">LoRa Beacon</div>

  <nav class="indice" aria-label="Índice">
    {#each INDICE as s, i (s)}<button type="button" style:--i={i} onclick={() => onir(i)}>{s}</button>{/each}
  </nav>

  <button type="button" class="cta" onclick={() => onir(0)}>Comenzar</button>

  <div class="adelanto" bind:clientWidth={anchoAdelanto} style:height="{800 * escala}px">
    <div class="lienzo" style:transform="scale({escala})"><AdelantoCI /></div>
  </div>

  <div class="titular">
    <h1>
      <span class="linea" style:--i={0}>LoRa</span>
      <span class="linea" style:--i={1}>Beacon</span>
    </h1>
    <p class="bajada">
      Contabilidad automática del personal desplegado para el comandante del incidente: quién está, desde cuándo, en qué estado
      y con qué tarea. Sin internet.
    </p>
    <div class="botones">
      <button type="button" class="pildora llena" onclick={() => onir(iDispositivo)}>El dispositivo</button>
      <button type="button" class="pildora" onclick={() => onir(iSoftware)}>El software</button>
    </div>
  </div>
</section>

<style>
  .portada {
    position: absolute;
    inset: 0;
    overflow: hidden;
    background: radial-gradient(ellipse 70% 60% at 80% 30%, #06080d 0%, var(--esc-negro) 70%);
    font-size: clamp(10px, 0.62vw, 13px);
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #8a8a8a;
  }

  /* Esquema de la malla: toda la mitad izquierda, 24 % de transparencia (opacidad 0,76), detrás del
     logo, del índice y del titular */
  .malla {
    position: absolute;
    left: 0;
    top: 3vh;
    bottom: 0;
    width: 50vw;
    opacity: 0;
    animation: a-opacidad 1.6s ease 0.9s forwards;
    --opacidad: 0.76;
  }

  /* Halo oscuro para que los textos se lean sobre el esquema */
  .logo,
  .indice {
    text-shadow:
      0 0 10px #000,
      0 0 4px #000,
      0 0 2px #000;
  }
  .titular::before {
    content: '';
    position: absolute;
    inset: -12% -16% -16% -10%;
    z-index: -1;
    background: radial-gradient(ellipse at 40% 50%, rgba(0, 0, 0, 0.88) 35%, transparent 72%);
    pointer-events: none;
  }

  .cinta {
    position: absolute;
    left: 0;
    right: 0;
    top: 0;
    height: 2.2em;
    padding: 0 1.6vw;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 0.85em;
    color: #5a5a5a;
    border-bottom: 1px solid #141414;
    animation: entrar 0.8s ease 0.5s both;
  }

  .logo {
    position: absolute;
    left: 2vw;
    top: 6.5vh;
    font-family: var(--fuente-marca);
    font-size: clamp(12px, 0.95vw, 19px);
    letter-spacing: 0.03em;
    color: var(--gris-0);
    animation: entrar 0.8s ease 0.6s both;
  }

  .indice {
    position: absolute;
    left: 28.6vw;
    top: 7.2vh;
    display: flex;
    flex-direction: row;
    gap: 2.6em;
    white-space: nowrap;
    color: #cfcfcf;
  }
  .indice button {
    animation: entrar 0.6s ease calc(0.7s + var(--i) * 0.08s) both;
    transition: color 0.2s ease;
  }
  .indice button:hover {
    color: var(--azul-300);
  }

  /* Los botones heredan la tipografía de la portada */
  button {
    font: inherit;
    letter-spacing: inherit;
    text-transform: inherit;
    color: inherit;
    background: none;
    border: 0;
    padding: 0;
    cursor: pointer;
  }

  .cta {
    position: absolute;
    right: 1.6vw;
    top: 4.2vh;
    padding: 0.95em 1.7em;
    border-radius: 999px;
    background: var(--gris-0);
    color: var(--gris-950);
    font-weight: 700;
    animation: entrar 0.8s ease 0.8s both;
  }

  /* Adelanto de la interfaz, en el lugar del globo: se asoma desde el borde derecho */
  .adelanto {
    position: absolute;
    right: -5vw;
    top: 13vh;
    width: 52vw;
    transform: perspective(1800px) rotateY(-16deg) rotateX(5deg) rotateZ(-1deg);
    transform-origin: right center;
    border-radius: 10px;
    box-shadow:
      0 0 0 1px rgba(138, 180, 248, 0.28),
      0 40px 140px -30px rgba(31, 95, 191, 0.55);
    overflow: hidden;
    text-transform: none;
    letter-spacing: normal;
    animation: adelanto 1.6s cubic-bezier(0.2, 0.7, 0.2, 1) 0.35s both;
    mask-image: linear-gradient(90deg, #000 70%, transparent 100%), linear-gradient(180deg, #000 75%, transparent 100%);
    mask-composite: intersect;
  }
  .lienzo {
    width: 1280px;
    height: 800px;
    transform-origin: top left;
  }

  /* Titular: abajo a la izquierda, sin alejarse tanto del centro */
  .titular {
    position: absolute;
    left: 14vw;
    bottom: 11vh;
    max-width: 40vw;
    isolation: isolate; /* el halo (::before) queda detrás del texto pero delante del esquema */
  }
  h1 {
    margin: 0;
    display: flex;
    flex-direction: column;
    font-family: var(--fuente-marca);
    font-weight: 400;
    font-size: clamp(48px, 6vw, 130px);
    line-height: 1.04;
    letter-spacing: 0;
  }
  .linea {
    width: max-content;
    background: linear-gradient(95deg, var(--gris-0) 0%, var(--gris-0) 35%, var(--azul-300) 75%, var(--azul-600) 110%);
    background-clip: text;
    -webkit-background-clip: text;
    color: transparent;
    mask-image: linear-gradient(90deg, #000 var(--rev), transparent calc(var(--rev) + 14%));
    animation: revelar 1.5s cubic-bezier(0.3, 0.6, 0.2, 1) calc(0.9s + var(--i) * 0.25s) both;
  }
  .linea:nth-child(2) {
    background-image: linear-gradient(95deg, var(--gris-0) 0%, var(--azul-300) 45%, var(--azul-600) 100%);
  }
  .bajada {
    margin: 1.8em 0 0;
    max-width: 34em;
    font-size: clamp(12px, 0.8vw, 16px);
    line-height: 1.5;
    letter-spacing: 0.01em;
    text-transform: none;
    color: var(--azul-300);
    opacity: 0.85;
    animation: entrar 1s ease 1.8s both;
  }
  .botones {
    display: flex;
    gap: 0.8em;
    margin-top: 2.6em;
    animation: entrar 1s ease 2s both;
  }
  .pildora {
    padding: 1em 1.8em;
    border-radius: 999px;
    border: 1px solid #2a2a2a;
    color: #6a6a6a;
    transition: border-color 0.2s ease, color 0.2s ease;
  }
  .pildora:hover {
    border-color: #4a4a4a;
    color: #b0b0b0;
  }
  .pildora.llena {
    background: #3a3a3a;
    border-color: #3a3a3a;
    color: #d8d8d8;
  }

  @keyframes entrar {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
  }
  @keyframes a-opacidad {
    to {
      opacity: var(--opacidad);
    }
  }
  @keyframes adelanto {
    from {
      opacity: 0;
      transform: perspective(1800px) rotateY(-24deg) rotateX(5deg) rotateZ(-1deg) translateX(8vw);
    }
  }
  @keyframes revelar {
    from {
      --rev: -14%;
    }
    to {
      --rev: 100%;
    }
  }
</style>
