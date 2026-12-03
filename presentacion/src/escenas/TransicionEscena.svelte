<script lang="ts">
  // Velo atmosférico inspirado en referencias/pantalla transicion a nueva diapositiva.png:
  // barrido con gradiente azul U2 que cubre la pantalla en su pico y revela la nueva diapositiva.
  interface Props {
    clave: number;
  }
  let { clave }: Props = $props();
</script>

{#if clave > 0}
  {#key clave}
    <div class="velo" aria-hidden="true">
      <div class="resplandor"></div>
      <div class="orbe"></div>
    </div>
  {/key}
{/if}

<style>
  .velo {
    position: fixed;
    inset: 0;
    z-index: 30;
    pointer-events: none;
    overflow: hidden;
    animation: velo-ciclo 580ms cubic-bezier(0.35, 0, 0.25, 1) forwards;
  }

  .resplandor {
    position: absolute;
    inset: -10% -15% -25% -15%;
    background:
      radial-gradient(ellipse 90% 55% at 50% 105%, rgba(255, 255, 255, 0.55) 0%, rgba(138, 180, 248, 0.72) 24%, rgba(31, 95, 191, 0.78) 54%, rgba(11, 42, 87, 0.94) 76%, #000000 100%),
      #000000;
    animation: barrido 580ms cubic-bezier(0.35, 0, 0.25, 1) forwards;
  }

  .orbe {
    position: absolute;
    left: 62%;
    top: 44%;
    width: 38vmax;
    height: 38vmax;
    border-radius: 50%;
    border: 1px solid rgba(138, 180, 248, 0.25);
    box-shadow: 0 0 80px -10px rgba(31, 95, 191, 0.55);
    transform: translate(-50%, -50%) scale(0.82);
    animation: orbe 580ms cubic-bezier(0.25, 0.7, 0.3, 1) forwards;
  }

  @keyframes velo-ciclo {
    0% {
      opacity: 0;
    }
    34% {
      opacity: 1;
    }
    52% {
      opacity: 1;
    }
    100% {
      opacity: 0;
    }
  }

  @keyframes barrido {
    0% {
      transform: translateY(14%);
    }
    45% {
      transform: translateY(0%);
    }
    100% {
      transform: translateY(-10%);
    }
  }

  @keyframes orbe {
    0% {
      opacity: 0;
      transform: translate(-50%, -50%) scale(0.76);
    }
    42% {
      opacity: 0.75;
      transform: translate(-50%, -50%) scale(1.02);
    }
    100% {
      opacity: 0;
      transform: translate(-50%, -50%) scale(1.22);
    }
  }
</style>
