<script lang="ts">
  // Escena 2: el nombre aparece de inmediato entre anillos concéntricos finos. Luego se abre un agujero
  // desde el centro que se expande rápido y deja ver la portada, que ya está montada debajo.
  import { onMount } from 'svelte';

  interface Props {
    /** Se llama cuando empieza a abrirse el agujero (la portada debe montarse debajo). */
    onabrir: () => void;
    /** Se llama cuando el agujero ya cubrió toda la pantalla. */
    onfin: () => void;
  }
  let { onabrir, onfin }: Props = $props();

  const ESPERA = 2300;
  const APERTURA = 950;

  // Radios (vw) y tonos medidos sobre la referencia, del anillo interior al exterior.
  const ANILLOS = [
    { r: 15.5, c: '#2c2c2c' },
    { r: 26.5, c: '#242424' },
    { r: 46.5, c: '#1c1c1c' },
    { r: 64, c: '#151515' },
  ];

  let abriendo = $state(false);

  onMount(() => {
    const a = window.setTimeout(() => {
      abriendo = true;
      onabrir();
    }, ESPERA);
    const b = window.setTimeout(onfin, ESPERA + APERTURA);
    return () => {
      clearTimeout(a);
      clearTimeout(b);
    };
  });
</script>

<section class="escena" class:abriendo style:--apertura="{APERTURA}ms" aria-label="LoRa Beacon">
  <div class="anillos" aria-hidden="true">
    {#each ANILLOS as a, i (a.r)}
      <div class="anillo" style:--r="{a.r}vw" style:--c={a.c} style:--i={i}></div>
    {/each}
  </div>
  <h1 class="marca">LoRa Beacon</h1>
  <div class="borde-hueco" aria-hidden="true"></div>
</section>

<style>
  .escena {
    position: absolute;
    inset: 0;
    background: var(--esc-negro);
    overflow: hidden;
  }
  .escena.abriendo {
    animation: hueco var(--apertura) cubic-bezier(0.7, 0, 0.84, 0) forwards;
    mask-image: radial-gradient(circle at 50% 50%, transparent var(--hueco), #000 calc(var(--hueco) + 1px));
  }

  .anillos {
    position: absolute;
    inset: 0;
    transition: transform var(--apertura, 950ms) cubic-bezier(0.7, 0, 0.84, 0);
  }
  .abriendo .anillos {
    transform: scale(1.3);
  }
  .anillo {
    position: absolute;
    left: 50%;
    top: 50%;
    width: calc(var(--r) * 2);
    aspect-ratio: 1;
    border: 1px solid var(--c);
    border-radius: 50%;
    transform: translate(-50%, -50%);
    animation: anillo 0.9s cubic-bezier(0.2, 0.7, 0.2, 1) calc(var(--i) * 90ms) both;
  }

  .marca {
    position: absolute;
    left: 50%;
    top: 50%;
    margin: 0;
    transform: translate(-50%, -50%);
    font-family: var(--fuente-marca);
    font-weight: 400;
    font-size: clamp(15px, 1.05vw, 24px);
    letter-spacing: 0.03em;
    text-transform: uppercase;
    color: var(--gris-0);
    white-space: nowrap;
  }

  /* Filo del agujero: una línea apenas visible que acompaña la apertura. */
  .borde-hueco {
    position: absolute;
    left: 50%;
    top: 50%;
    width: calc(var(--hueco) * 2 + 6px);
    aspect-ratio: 1;
    border-radius: 50%;
    border: 1px solid rgba(255, 255, 255, 0.35);
    transform: translate(-50%, -50%);
    opacity: 0;
  }
  .abriendo .borde-hueco {
    opacity: 1;
  }

  @keyframes hueco {
    from {
      --hueco: 0px;
    }
    to {
      --hueco: 150vmax;
    }
  }
  @keyframes anillo {
    from {
      opacity: 0;
      transform: translate(-50%, -50%) scale(0.94);
    }
  }
</style>
