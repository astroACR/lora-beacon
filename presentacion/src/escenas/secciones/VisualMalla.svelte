<script lang="ts">
  // Sección 4 ("Hasta el gateway"): EsquemaMalla en formato amplio con 3 modos alternables o cíclicos
  // (solo la infraestructura retransmite (D98), repetidor en altura cruzando quebrada, mayday directo
  // con confirmación + respaldo)
  // más leyenda de roles, enlace USB al computador del PM y parámetros mínimos de radio.
  import { onMount } from 'svelte';
  import EsquemaMalla, { type ModoMalla } from '../../lib/EsquemaMalla.svelte';

  const MODOS: { id: ModoMalla; titulo: string; detalle: string }[] = [
    {
      id: 'malla',
      titulo: '1. La infraestructura retransmite',
      detalle: 'Los wearables solo transmiten; repetidores y gateway reenvían por el canal privado hasta el puesto de mando.',
    },
    {
      id: 'repetidor',
      titulo: '2. Repetidor en quebrada',
      detalle: 'Antena de 5,8 dBi en altura (carro, techo o trípode) para salvar cerros y quebradas.',
    },
    {
      id: 'mayday',
      titulo: '3. Mayday + confirmación y respaldo',
      detalle: 'Envío directo al gateway más difusión de respaldo; el servidor confirma y el equipo vibra.',
    },
  ];

  let indice = $state(0);
  let manual = $state(false);
  const actual = $derived(MODOS[indice]);

  onMount(() => {
    const id = window.setInterval(() => {
      if (!manual) indice = (indice + 1) % MODOS.length;
    }, 9000);
    return () => clearInterval(id);
  });

  function elegir(i: number) {
    indice = i;
    manual = true;
  }
</script>

<div class="escena-malla">
  <div class="barra-modos">
    <div class="tabs" role="tablist" aria-label="Modos de propagación">
      {#each MODOS as m, i (m.id)}
        <button type="button" role="tab" aria-selected={i === indice} class:activo={i === indice} onclick={() => elegir(i)}>
          {m.titulo}
        </button>
      {/each}
    </div>
    <p class="descripcion">{actual.detalle}</p>
  </div>

  <div class="lienzo">
    <EsquemaMalla modo={actual.id} centrado={true} />

    <div class="tarjeta-usb">
      <span class="usb-rotulo">En el puesto de mando</span>
      <div class="usb-flujo">
        <span class="nodo-pm">PM</span>
        <span class="cable">── USB datos ──</span>
        <span class="pc">Laptop servidor local</span>
      </div>
    </div>
  </div>

  <div class="pie-tecnico">
    <div class="leyenda">
      <span><i class="simb simb-b"></i> Bombero (wearable)</span>
      <span><i class="simb simb-rf">RF</i> Repetidor de campo</span>
      <span><i class="simb simb-pm">PM</i> Gateway puesto de mando</span>
      {#if actual.id === 'mayday'}
        <span class="ack"><i class="simb simb-ack"></i> Confirmación (ACK)</span>
      {/if}
    </div>
    <div class="radio-chips">
      <span>915 MHz · Región ANZ</span>
      <span>ShortSlow</span>
      <span>Canal privado</span>
      <span>Sin internet</span>
    </div>
  </div>
</div>

<style>
  .escena-malla {
    display: grid;
    grid-template-rows: auto 1fr auto;
    gap: 0.9em;
    height: 100%;
    width: 100%;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .barra-modos {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.8em 1.4em;
  }

  .tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5em;
  }

  button {
    font: inherit;
    font-size: 0.84em;
    padding: 0.48em 1em;
    border-radius: 999px;
    border: 1px solid #242b36;
    background: #0b0e14;
    color: var(--gris-300);
    cursor: pointer;
    transition: border-color 0.2s ease, background 0.2s ease, color 0.2s ease;
  }
  button:hover {
    border-color: var(--azul-300);
    color: var(--gris-0);
  }
  button.activo {
    border-color: var(--azul-300);
    background: rgba(138, 180, 248, 0.16);
    color: var(--azul-300);
    font-weight: 700;
  }

  .descripcion {
    margin: 0;
    font-size: 0.9em;
    color: var(--gris-300);
  }

  .lienzo {
    position: relative;
    min-height: 0;
    border-radius: 12px;
    border: 1px solid #1b212c;
    background: radial-gradient(ellipse 80% 70% at 50% 50%, #0b1019 0%, #050608 100%);
    overflow: hidden;
  }

  .tarjeta-usb {
    position: absolute;
    right: 1em;
    bottom: 1em;
    padding: 0.7em 1em;
    border-radius: 10px;
    border: 1px solid #263142;
    background: rgba(10, 12, 16, 0.88);
    display: grid;
    gap: 0.3em;
  }
  .usb-rotulo {
    font-size: 0.7em;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--gris-500);
  }
  .usb-flujo {
    display: flex;
    align-items: center;
    gap: 0.5em;
    font-size: 0.82em;
    font-weight: 700;
    color: var(--gris-0);
  }
  .nodo-pm {
    padding: 0.15em 0.45em;
    border-radius: 4px;
    background: var(--color-accion-primaria);
    color: var(--color-accion-sobre-primaria);
    font-size: 0.85em;
  }
  .cable {
    color: var(--azul-300);
    font-weight: 400;
    font-variant-numeric: tabular-nums;
  }

  .pie-tecnico {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.8em;
  }

  .leyenda,
  .radio-chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 1em;
    font-size: 0.82em;
    color: var(--gris-300);
  }
  .leyenda span {
    display: inline-flex;
    align-items: center;
    gap: 0.45em;
  }
  .simb {
    display: inline-grid;
    place-items: center;
    font-style: normal;
    font-size: 0.72em;
    font-weight: 700;
  }
  .simb-b {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: var(--color-estado-ok-relleno);
  }
  .simb-rf {
    padding: 1px 4px;
    border-radius: 4px;
    border: 1.5px solid var(--color-accion-primaria);
    color: var(--color-accion-primaria);
  }
  .simb-pm {
    padding: 1px 4px;
    border-radius: 3px;
    background: var(--color-accion-primaria);
    color: var(--color-accion-sobre-primaria);
  }
  .simb-ack {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--verde-300);
  }

  .radio-chips span {
    padding: 0.25em 0.7em;
    border-radius: 999px;
    border: 1px solid #1e242d;
    background: #0a0c10;
    color: var(--gris-300);
    font-size: 0.92em;
  }
</style>
