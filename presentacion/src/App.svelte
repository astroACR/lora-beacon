<script lang="ts">
  // Secuencia: intro (1) mapa con beacons → (2) nombre entre anillos → agujero que se abre →
  // (3) portada; después, las secciones de contenido con transición atmosférica.
  // Controles:
  //   intro: el botón de arriba al centro, Espacio, Enter o → saltan a la portada.
  //   portada: → / Espacio / Enter comienzan; R (o el botón) repite el intro.
  //   secciones: → / Espacio / AvPág avanzan; ← / RePág retroceden; 1–6 saltan a una sección;
  //   N alterna las notas del expositor; Inicio o Esc vuelven a la portada (o cierran pantalla completa/notas).
  import { onDestroy } from 'svelte';
  import EscenaMapa from './escenas/EscenaMapa.svelte';
  import EscenaAnillos from './escenas/EscenaAnillos.svelte';
  import EscenaPortada from './escenas/EscenaPortada.svelte';
  import EscenaSeccion from './escenas/EscenaSeccion.svelte';
  import TransicionEscena from './escenas/TransicionEscena.svelte';
  import { SECCIONES } from './lib/secciones';

  type Fase = 'mapa' | 'anillos' | 'portada' | 'seccion';
  let fase = $state<Fase>('mapa');
  let portada = $state(false); // montada debajo de los anillos desde que se abre el agujero
  let ciclo = $state(0);
  let actual = $state(0);
  let notasAbiertas = $state(false);
  let softwareLleno = $state(false);
  let claveTransicion = $state(0);
  let timerCambio: number | undefined;

  const enIntro = $derived(fase === 'mapa' || fase === 'anillos');

  function cancelarTransicion() {
    if (timerCambio !== undefined) {
      clearTimeout(timerCambio);
      timerCambio = undefined;
    }
  }

  function transicionar(aplicar: () => void) {
    cancelarTransicion();
    claveTransicion++;
    timerCambio = window.setTimeout(() => {
      timerCambio = undefined;
      aplicar();
    }, 230);
  }

  onDestroy(cancelarTransicion);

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
    cancelarTransicion();
    notasAbiertas = false;
    softwareLleno = false;
    portada = false;
    fase = 'mapa';
    ciclo++;
  }
  function ir(i: number) {
    const destino = Math.max(0, Math.min(SECCIONES.length - 1, i));
    if (fase === 'seccion' && destino === actual) return;
    softwareLleno = false;
    transicionar(() => {
      actual = destino;
      fase = 'seccion';
    });
  }
  function inicio() {
    if (fase === 'portada') return;
    softwareLleno = false;
    transicionar(() => {
      portada = true;
      fase = 'portada';
    });
  }

  function tecla(e: KeyboardEvent) {
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
    // Espacio o Enter sobre un botón enfocado ya lo activan; no avanzar además.
    if (e.target instanceof HTMLButtonElement && (e.key === ' ' || e.key === 'Enter')) return;
    const adelante = [' ', 'Enter', 'ArrowRight', 'PageDown'].includes(e.key);
    const atras = ['ArrowLeft', 'PageUp'].includes(e.key);

    if (fase === 'seccion' && e.key.toLowerCase() === 'n') {
      notasAbiertas = !notasAbiertas;
      e.preventDefault();
      return;
    }

    if (e.key === 'Escape') {
      if (softwareLleno) {
        softwareLleno = false;
        e.preventDefault();
        return;
      }
      if (notasAbiertas) {
        notasAbiertas = false;
        e.preventDefault();
        return;
      }
    }

    if (enIntro) {
      if (adelante) terminar();
      else return;
    } else if (fase === 'portada') {
      if (adelante) ir(0);
      else if (e.key.toLowerCase() === 'r') repetir();
      else return;
    } else {
      const n = Number(e.key);
      if (adelante) ir(actual + 1);
      else if (atras) {
        if (actual === 0) inicio();
        else ir(actual - 1);
      } else if (e.key === 'Home' || e.key === 'Escape') inicio();
      else if (n >= 1 && n <= SECCIONES.length) ir(n - 1);
      else return;
    }
    e.preventDefault();
  }
</script>

<svelte:window onkeydown={tecla} />

{#key ciclo}
  {#if portada && fase !== 'seccion'}<EscenaPortada onir={ir} />{/if}
  {#if fase === 'anillos'}<EscenaAnillos onabrir={abrirPortada} onfin={terminar} />{/if}
  {#if fase === 'mapa'}<EscenaMapa onfin={aAnillos} />{/if}
{/key}

{#if fase === 'seccion'}
  <EscenaSeccion
    {actual}
    {notasAbiertas}
    bind:softwareLleno
    onir={ir}
    oninicio={inicio}
    ontogglenotas={() => (notasAbiertas = !notasAbiertas)}
  />
{/if}

<TransicionEscena clave={claveTransicion} />

{#if fase !== 'seccion'}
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
{/if}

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
