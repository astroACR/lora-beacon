<script lang="ts">
  // Diapositivas de contenido de la presentación. La cabecera (logo e índice) queda en el mismo lugar
  // que en la portada para mantener la continuidad visual. La audiencia ve solo titular, puntos breves
  // y la escena visual protagonista; las notas del expositor, el tiempo y las fuentes viven ocultas
  // tras la tecla N.
  import { onMount } from 'svelte';
  import { SECCIONES } from '../lib/secciones';
  import VisualIdea from './secciones/VisualIdea.svelte';
  import VisualDispositivo from './secciones/VisualDispositivo.svelte';
  import VisualFuncionamiento from './secciones/VisualFuncionamiento.svelte';
  import VisualMalla from './secciones/VisualMalla.svelte';
  import VisualSoftware from './secciones/VisualSoftware.svelte';
  import VisualConversacion from './secciones/VisualConversacion.svelte';

  let {
    actual,
    notasAbiertas = false,
    softwareLleno = $bindable(false),
    onir,
    oninicio,
    ontogglenotas,
  }: {
    actual: number;
    notasAbiertas?: boolean;
    softwareLleno?: boolean;
    onir: (seccion: number) => void;
    oninicio: () => void;
    ontogglenotas: () => void;
  } = $props();

  const s = $derived(SECCIONES[actual]);
  const dos = (n: number) => String(n).padStart(2, '0');
  const minutos = (seg: number) => `${Math.floor(seg / 60)}:${dos(seg % 60)}`;
  const total = SECCIONES.reduce((a, x) => a + x.duracion, 0);

  let transcurrido = $state(0);
  onMount(() => {
    const id = window.setInterval(() => transcurrido++, 1000);
    return () => clearInterval(id);
  });
</script>

<section class="seccion" aria-label={s.nombre}>
  <header class="cinta">
    <span>Cuerpo de Bomberos de Peñaflor · Presentación del proyecto</span>
    <span>LoRa Beacon · V1 Forestal</span>
  </header>

  <button type="button" class="logo" onclick={oninicio} title="Volver a la portada (Inicio)">LoRa Beacon</button>

  <nav class="indice" aria-label="Índice">
    {#each SECCIONES as x, i (x.nombre)}
      <button type="button" class:activa={i === actual} aria-current={i === actual ? 'step' : undefined} onclick={() => onir(i)}>
        {x.nombre}
      </button>
    {/each}
  </nav>

  {#key actual}
    {#if s.disposicion === 'dividida'}
      <div class="cuerpo dividida">
        <div class="texto">
          <div class="rotulo">
            <span class="numero">{dos(actual + 1)}</span>
            <span>{s.nombre}</span>
          </div>
          <h2>{s.titulo}</h2>
          <ul class="puntos">
            {#each s.puntos as p, i (i)}<li style:--i={i}>{p}</li>{/each}
          </ul>
        </div>

        <div class="visual">
          {#if s.id === 'idea'}
            <VisualIdea />
          {:else if s.id === 'dispositivo'}
            <VisualDispositivo />
          {:else if s.id === 'funcionamiento'}
            <VisualFuncionamiento />
          {/if}
        </div>
      </div>
    {:else if s.disposicion === 'amplia'}
      <div class="cuerpo amplia">
        <div class="cabecera-amplia">
          <div class="rotulo">
            <span class="numero">{dos(actual + 1)}</span>
            <span>{s.nombre}</span>
          </div>
          <h2>{s.titulo}</h2>
        </div>

        <div class="visual-amplio">
          {#if s.id === 'malla'}
            <VisualMalla />
          {:else if s.id === 'software'}
            <VisualSoftware bind:pantallaCompleta={softwareLleno} />
          {/if}
        </div>
      </div>
    {:else}
      <div class="cuerpo completa">
        <div class="cabecera-amplia">
          <div class="rotulo">
            <span class="numero">{dos(actual + 1)}</span>
            <span>{s.nombre}</span>
          </div>
          <h2>{s.titulo}</h2>
        </div>

        <div class="visual-amplio">
          <VisualConversacion />
        </div>
      </div>
    {/if}
  {/key}

  {#if notasAbiertas}
    <aside class="notas" aria-label="Notas del expositor">
      <div class="notas-cabecera">
        <strong>Notas · {s.nombre}</strong>
        <span>Sección ≈ {minutos(s.duracion)} · Total {minutos(transcurrido)} / {minutos(total)}</span>
        <button type="button" onclick={ontogglenotas} title="Cerrar notas (N)">✕</button>
      </div>
      <ul>
        {#each s.notas as n, i (i)}<li>{n}</li>{/each}
      </ul>
      <div class="notas-fuentes">Fuentes: {s.fuentes}</div>
    </aside>
  {/if}

  <footer class="pie">
    <div class="progreso" aria-hidden="true">
      {#each SECCIONES as x, i (x.nombre)}<span class:hecha={i <= actual} style:flex={x.duracion}></span>{/each}
    </div>
    <span class="contador">{dos(actual + 1)} / {dos(SECCIONES.length)}</span>
    <span class="ayuda">← → avanzar · Inicio: portada · N: notas</span>
  </footer>
</section>

<style>
  .seccion {
    position: absolute;
    inset: 0;
    overflow: hidden;
    background: radial-gradient(ellipse 70% 60% at 80% 30%, #06080d 0%, var(--esc-negro) 70%);
    font-size: clamp(10px, 0.62vw, 13px);
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #8a8a8a;
  }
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

  /* Cabecera: mismas posiciones que en la portada */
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
  }
  .logo {
    position: absolute;
    left: 2vw;
    top: 6.5vh;
    font-family: var(--fuente-marca);
    font-size: clamp(12px, 0.95vw, 19px);
    letter-spacing: 0.03em;
    color: var(--gris-0);
  }
  .indice {
    position: absolute;
    left: 28.6vw;
    top: 7.2vh;
    display: flex;
    gap: 2.6em;
    white-space: nowrap;
    color: #5f5f5f;
  }
  .indice button {
    position: relative;
    transition: color 0.2s ease;
  }
  .indice button:hover {
    color: #cfcfcf;
  }
  .indice .activa {
    color: var(--gris-0);
  }
  .indice .activa::after {
    content: '';
    position: absolute;
    left: 0;
    right: 0;
    bottom: -0.8em;
    height: 1px;
    background: var(--azul-300);
  }

  /* Cuerpo común */
  .cuerpo {
    position: absolute;
    left: 2vw;
    right: 2vw;
    top: 15.5vh;
    bottom: 9vh;
    animation: entrar 0.55s cubic-bezier(0.2, 0.7, 0.2, 1) both;
  }

  .cuerpo.dividida {
    display: grid;
    grid-template-columns: minmax(0, 0.78fr) minmax(0, 1.22fr);
    gap: 3.4vw;
    align-items: center;
  }

  .cuerpo.amplia,
  .cuerpo.completa {
    display: grid;
    grid-template-rows: auto 1fr;
    gap: 1.4em;
  }

  .cabecera-amplia {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 0.8em 2em;
  }
  .cabecera-amplia h2 {
    margin: 0;
    max-width: none;
    font-size: clamp(22px, 2.05vw, 40px);
  }

  .visual,
  .visual-amplio {
    min-height: 0;
    height: 100%;
    display: flex;
    align-items: center;
  }
  .visual-amplio {
    align-items: stretch;
  }

  .rotulo {
    display: flex;
    align-items: center;
    gap: 1.2em;
    color: var(--azul-300);
  }
  .numero {
    font-variant-numeric: tabular-nums;
    color: #5a5a5a;
  }
  h2 {
    margin: 0.9em 0 0;
    max-width: 15em;
    font-family: var(--fuente-texto);
    font-weight: 400;
    font-size: clamp(24px, 2.35vw, 48px);
    line-height: 1.12;
    letter-spacing: -0.01em;
    text-transform: none;
    color: var(--gris-0);
  }

  .puntos {
    margin: 2em 0 0;
    padding: 0;
    list-style: none;
    display: grid;
    gap: 1em;
    max-width: 36em;
    font-size: clamp(13px, 0.92vw, 18px);
    line-height: 1.45;
    letter-spacing: 0.01em;
    text-transform: none;
    color: #c2c8d1;
  }
  .puntos li {
    position: relative;
    padding-left: 1.2em;
    animation: entrar 0.55s ease calc(0.12s + var(--i) * 0.07s) both;
  }
  .puntos li::before {
    content: '';
    position: absolute;
    left: 0;
    top: 0.52em;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--azul-300);
  }

  /* Panel oculto de notas del expositor (tecla N) */
  .notas {
    position: fixed;
    right: 2vw;
    bottom: 8.5vh;
    z-index: 25;
    width: min(460px, 90vw);
    padding: 1.1em 1.3em;
    border-radius: 10px;
    border: 1px solid #2b3544;
    background: rgba(10, 13, 18, 0.94);
    backdrop-filter: blur(10px);
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.75);
    text-transform: none;
    letter-spacing: 0.01em;
    color: var(--gris-300);
    display: grid;
    gap: 0.7em;
  }
  .notas-cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.8em;
    font-size: 0.9em;
  }
  .notas-cabecera strong {
    color: var(--azul-300);
  }
  .notas-cabecera span {
    font-size: 0.86em;
    color: var(--gris-500);
    font-variant-numeric: tabular-nums;
  }
  .notas ul {
    margin: 0;
    padding-left: 1.2em;
    display: grid;
    gap: 0.45em;
    font-size: 0.92em;
    line-height: 1.42;
  }
  .notas-fuentes {
    font-size: 0.8em;
    color: var(--gris-500);
    border-top: 1px solid #1e242d;
    padding-top: 0.55em;
  }

  /* Pie: progreso proporcional al tiempo de cada sección */
  .pie {
    position: absolute;
    left: 2vw;
    right: 2vw;
    bottom: 3.2vh;
    display: flex;
    align-items: center;
    gap: 2em;
    color: #4a4a4a;
  }
  .progreso {
    flex: 1;
    display: flex;
    gap: 4px;
  }
  .progreso span {
    height: 2px;
    background: #1c1c1c;
    transition: background 0.4s ease;
  }
  .progreso .hecha {
    background: #5a5a5a;
  }
  .contador {
    font-variant-numeric: tabular-nums;
    color: #8a8a8a;
  }

  @keyframes entrar {
    from {
      opacity: 0;
      transform: translateY(10px);
    }
  }
</style>
