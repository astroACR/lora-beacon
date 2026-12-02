<script lang="ts">
  // Secuencia del intro: 1) mapa con beacons, zoom e interferencia → 2) nombre entre anillos → agujero
  // que se abre desde el centro → 3) portada.
  // Controles: el botón de arriba al centro (o Espacio, Enter, →) salta a la portada; en la portada
  // el mismo botón (o R) repite el intro.
  import EscenaMapa from './escenas/EscenaMapa.svelte';
  import EscenaAnillos from './escenas/EscenaAnillos.svelte';
  import EscenaPortada from './escenas/EscenaPortada.svelte';

  type Fase = 'mapa' | 'anillos' | 'portada';
  let fase = $state<Fase>('mapa');
  let portada = $state(false); // montada debajo de los anillos desde que se abre el agujero
  let ciclo = $state(0);

  function aAnillos() {
    fase = 'anillos';
  }
  function abrirPortada() {
    portada = true;
  }
  function terminar() {
    portada = true;
    fase = 'portada';
  }
  function repetir() {
    portada = false;
    fase = 'mapa';
    ciclo++;
  }

  function tecla(e: KeyboardEvent) {
    if (fase !== 'portada' && [' ', 'Enter', 'ArrowRight'].includes(e.key)) {
      e.preventDefault();
      terminar();
    } else if (fase === 'portada' && e.key.toLowerCase() === 'r') {
      repetir();
    }
  }
</script>

<svelte:window onkeydown={tecla} />

{#key ciclo}
  {#if portada}<EscenaPortada />{/if}
  {#if fase === 'anillos'}<EscenaAnillos onabrir={abrirPortada} onfin={terminar} />{/if}
  {#if fase === 'mapa'}<EscenaMapa onfin={aAnillos} />{/if}
{/key}

<button
  type="button"
  class="control"
  onclick={fase === 'portada' ? repetir : terminar}
  title={fase === 'portada' ? 'Repetir el intro (R)' : 'Saltar el intro (Espacio)'}
  aria-label={fase === 'portada' ? 'Repetir el intro' : 'Saltar el intro'}
>
  {#if fase === 'portada'}
    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8a4.5 4.5 0 1 0 1.4-3.3" fill="none" stroke="currentColor" stroke-width="1.6" /><path d="M3 2.5v3h3" fill="none" stroke="currentColor" stroke-width="1.6" /></svg>
  {:else}
    <svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 3l6 5-6 5z" fill="currentColor" /><rect x="11" y="3" width="1.8" height="10" fill="currentColor" /></svg>
  {/if}
</button>

<style>
  .control {
    position: fixed;
    left: 50%;
    top: 1.4vh;
    z-index: 10;
    width: 34px;
    height: 34px;
    display: grid;
    place-items: center;
    transform: translateX(-50%);
    border: 1px solid #262626;
    border-radius: 7px;
    background: #161616;
    color: #d0d0d0;
    cursor: pointer;
    transition: background 0.2s ease;
  }
  .control:hover {
    background: #222;
  }
  .control svg {
    width: 14px;
    height: 14px;
  }
</style>
