<script lang="ts">
  // Diapositivas de contenido. Por ahora son placeholders: cada una muestra su titular, el guion
  // previsto, el tiempo asignado y un recuadro con lo que irá en su animación. La cabecera (logo e
  // índice) queda en el mismo lugar que en la portada, para que el paso entre ambas sea continuo.
  import { SECCIONES, URL_INTERFAZ } from '../lib/secciones';

  let {
    actual,
    onir,
    oninicio,
  }: { actual: number; onir: (seccion: number) => void; oninicio: () => void } = $props();

  const s = $derived(SECCIONES[actual]);
  const dos = (n: number) => String(n).padStart(2, '0');
  const minutos = (seg: number) => `${Math.floor(seg / 60)}:${dos(seg % 60)}`;
  const total = SECCIONES.reduce((a, x) => a + x.duracion, 0);
</script>

<section class="seccion" aria-label={s.nombre}>
  <header class="cinta">
    <span>Cuerpo de Bomberos de Peñaflor · Presentación del proyecto</span>
    <span>Guion total ≈ {minutos(total)} min</span>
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
    <div class="cuerpo">
      <div class="texto">
        <div class="rotulo">
          <span class="numero">{dos(actual + 1)}</span>
          <span>{s.nombre}</span>
          <span class="chip">Placeholder</span>
        </div>
        <h2>{s.titulo}</h2>
        <ol class="guion">
          {#each s.guion as g, i (i)}<li style:--i={i}>{g}</li>{/each}
        </ol>
        <dl class="meta">
          <div><dt>Tiempo</dt><dd>≈ {minutos(s.duracion)}</dd></div>
          <div><dt>Fuentes</dt><dd>{s.fuentes}</dd></div>
        </dl>
      </div>

      <figure class="visual">
        <div class="marco">
          <span class="esquina">Placeholder</span>
          <strong>{s.visual.etiqueta}</strong>
          <span class="detalle">{s.visual.detalle}</span>
          {#if s.nombre === 'El software'}
            <a class="vivo" href={URL_INTERFAZ} target="_blank" rel="noopener">Abrir la interfaz en vivo ↗</a>
            <span class="detalle">{URL_INTERFAZ.replace('http://', '')}</span>
          {/if}
        </div>
        {#if s.pendiente}
          <figcaption class="pendiente"><span>Falta</span>{s.pendiente}</figcaption>
        {/if}
      </figure>
    </div>
  {/key}

  <footer class="pie">
    <div class="progreso" aria-hidden="true">
      {#each SECCIONES as x, i (x.nombre)}<span class:hecha={i <= actual} style:flex={x.duracion}></span>{/each}
    </div>
    <span class="contador">{dos(actual + 1)} / {dos(SECCIONES.length)}</span>
    <span class="ayuda">← → avanzar · Inicio: portada</span>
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

  /* Cuerpo: texto a la izquierda, recuadro visual a la derecha */
  .cuerpo {
    position: absolute;
    left: 2vw;
    right: 2vw;
    top: 17vh;
    bottom: 10vh;
    display: grid;
    grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr);
    gap: 4vw;
    align-items: center;
    animation: entrar 0.7s cubic-bezier(0.2, 0.7, 0.2, 1) both;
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
  .chip {
    padding: 0.25em 0.8em;
    border: 1px dashed #3a3a3a;
    border-radius: 999px;
    color: #6a6a6a;
    font-size: 0.85em;
  }
  h2 {
    margin: 1.4em 0 0;
    max-width: 16em;
    font-family: var(--fuente-texto);
    font-weight: 400;
    font-size: clamp(26px, 2.6vw, 54px);
    line-height: 1.12;
    letter-spacing: -0.01em;
    text-transform: none;
    color: var(--gris-0);
  }
  .guion {
    margin: 2.4em 0 0;
    padding: 0;
    list-style: none;
    counter-reset: g;
    display: grid;
    gap: 0.9em;
    max-width: 44em;
    font-size: clamp(12px, 0.82vw, 16px);
    line-height: 1.45;
    letter-spacing: 0.01em;
    text-transform: none;
    color: #b8b8b8;
  }
  .guion li {
    counter-increment: g;
    display: grid;
    grid-template-columns: 2.2em 1fr;
    animation: entrar 0.6s ease calc(0.15s + var(--i) * 0.06s) both;
  }
  .guion li::before {
    content: counter(g, decimal-leading-zero);
    color: #4a4a4a;
    font-variant-numeric: tabular-nums;
  }
  .meta {
    margin: 3em 0 0;
    display: flex;
    gap: 3em;
  }
  .meta div {
    display: grid;
    gap: 0.4em;
  }
  .meta dt {
    color: #4a4a4a;
  }
  .meta dd {
    margin: 0;
    color: #8a8a8a;
    text-transform: none;
    letter-spacing: 0.02em;
  }

  .visual {
    margin: 0;
    display: grid;
    gap: 1.2em;
  }
  .marco {
    position: relative;
    aspect-ratio: 16 / 10;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 1em;
    padding: 2em;
    text-align: center;
    border: 1px dashed #2e2e2e;
    border-radius: 10px;
    background:
      repeating-linear-gradient(135deg, transparent 0 14px, rgba(255, 255, 255, 0.012) 14px 15px),
      #070707;
  }
  .esquina {
    position: absolute;
    left: 1.4em;
    top: 1.2em;
    color: #4a4a4a;
  }
  .marco strong {
    font-weight: 400;
    font-size: clamp(14px, 1.1vw, 22px);
    letter-spacing: 0.06em;
    color: #d0d0d0;
  }
  .detalle {
    max-width: 30em;
    text-transform: none;
    letter-spacing: 0.02em;
    color: #6a6a6a;
  }
  .vivo {
    margin-top: 1em;
    padding: 0.95em 1.7em;
    border-radius: 999px;
    background: var(--gris-0);
    color: var(--gris-950);
    font-weight: 700;
    text-decoration: none;
  }
  .pendiente {
    display: flex;
    gap: 1em;
    align-items: baseline;
    text-transform: none;
    letter-spacing: 0.02em;
    line-height: 1.5;
    color: #8a8a8a;
  }
  .pendiente span {
    flex: none;
    padding: 0.15em 0.7em;
    border-radius: 4px;
    background: var(--ambar-800);
    color: var(--ambar-100);
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-size: 0.85em;
  }

  /* Pie: progreso proporcional al tiempo de cada sección */
  .pie {
    position: absolute;
    left: 2vw;
    right: 2vw;
    bottom: 3.5vh;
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
