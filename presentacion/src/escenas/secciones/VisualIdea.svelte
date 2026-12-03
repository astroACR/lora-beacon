<script lang="ts">
  // Sección 1 ("La idea"): contraste entre la contabilidad actual en terreno (radio + registro manual)
  // y la propuesta de LoRa Beacon, junto a la línea de evolución por versiones V1 -> V2 -> V3.
  const VERSIONES = [
    {
      codigo: 'V1',
      nombre: 'Forestal',
      estado: 'Prioridad actual',
      activa: true,
      detalle: 'Wearable autónomo, repetidor de campo, gateway USB e interfaz del CI con mapa y cuadrillas.',
      meta: 'H1: entrega ≥ 95 % · SUS ≥ 70',
    },
    {
      codigo: 'V2',
      nombre: 'Estructural',
      estado: 'Etapas finales',
      activa: false,
      detalle: 'Piso por barómetro diferencial, registro manual de entrada/salida y sellado térmico Clase I y II.',
      meta: 'H4: piso correcto ≥ 90 %',
    },
    {
      codigo: 'V3',
      nombre: 'Búsqueda RIT',
      estado: 'Etapas finales',
      activa: false,
      detalle: 'Respondedor UWB en el wearable y receptor direccional de distancia y ángulo para el equipo RIT.',
      meta: 'H3: menor tiempo de búsqueda',
    },
  ];
</script>

<div class="escena-idea">
  <div class="contraste">
    <article class="tarjeta antes" style:--i={0}>
      <span class="etiqueta">Hoy en terreno</span>
      <h3>Radio + registro manual</h3>
      <p>Pizarra o planilla en el puesto de mando. Sin posición continua ni alertas automáticas de inmovilidad o mayday.</p>
    </article>

    <div class="flecha" aria-hidden="true">→</div>

    <article class="tarjeta ahora" style:--i={1}>
      <span class="etiqueta">LoRa Beacon</span>
      <h3>Contabilidad automática offline</h3>
      <p>Quién está, desde cuándo, en qué estado y con qué tarea. Complementa el SCI y el PASS; no los reemplaza.</p>
    </article>
  </div>

  <div class="ruta">
    <div class="linea-base" aria-hidden="true"><div class="progreso"></div></div>
    <div class="versiones">
      {#each VERSIONES as v, i (v.codigo)}
        <article class="version" class:activa={v.activa} style:--i={i + 2}>
          <div class="cabecera">
            <span class="codigo">{v.codigo}</span>
            <span class="estado">{v.estado}</span>
          </div>
          <h4>{v.nombre}</h4>
          <p>{v.detalle}</p>
          <span class="meta">{v.meta}</span>
        </article>
      {/each}
    </div>
  </div>
</div>

<style>
  .escena-idea {
    display: grid;
    gap: 1.8em;
    width: 100%;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .contraste {
    display: grid;
    grid-template-columns: 1fr auto 1fr;
    gap: 1em;
    align-items: center;
  }

  .tarjeta {
    padding: 1.3em 1.4em;
    border-radius: 10px;
    border: 1px solid #202630;
    background: #0d1016;
    display: grid;
    gap: 0.45em;
    animation: subir 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) calc(var(--i) * 140ms) both;
  }
  .tarjeta.ahora {
    border-color: rgba(138, 180, 248, 0.42);
    background: linear-gradient(155deg, rgba(31, 95, 191, 0.16) 0%, #0d1016 70%);
  }

  .etiqueta {
    font-size: 0.78em;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--gris-500);
    font-weight: 700;
  }
  .ahora .etiqueta {
    color: var(--azul-300);
  }

  h3,
  h4 {
    margin: 0;
    color: var(--gris-0);
    font-weight: 700;
    font-size: 1.15em;
  }

  p {
    margin: 0;
    color: var(--gris-300);
    font-size: 0.92em;
    line-height: 1.45;
  }

  .flecha {
    color: var(--azul-300);
    font-size: 1.5em;
    font-weight: 700;
    animation: pulsar 2.2s ease-in-out infinite;
  }

  .ruta {
    position: relative;
    padding-top: 1.2em;
  }
  .linea-base {
    position: relative;
    height: 2px;
    background: #1f2630;
    margin-bottom: 1.4em;
    overflow: hidden;
    border-radius: 999px;
  }
  .progreso {
    width: 38%;
    height: 100%;
    background: linear-gradient(90deg, var(--azul-600), var(--azul-300));
    animation: trazar 1.1s cubic-bezier(0.2, 0.7, 0.2, 1) 0.35s both;
  }

  .versiones {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1em;
  }

  .version {
    position: relative;
    padding: 1.2em 1.25em;
    border-radius: 10px;
    border: 1px solid #1e242d;
    background: #0a0c10;
    display: grid;
    gap: 0.5em;
    align-content: start;
    animation: subir 0.6s cubic-bezier(0.2, 0.7, 0.2, 1) calc(var(--i) * 140ms) both;
  }
  .version::before {
    content: '';
    position: absolute;
    left: 1.25em;
    top: -1.78em;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #2b3340;
    border: 2px solid var(--esc-negro);
  }
  .version.activa {
    border-color: var(--azul-300);
    background: linear-gradient(180deg, rgba(138, 180, 248, 0.12) 0%, #0b0f16 100%);
    box-shadow: 0 18px 50px -24px rgba(31, 95, 191, 0.65);
  }
  .version.activa::before {
    background: var(--azul-300);
    box-shadow: 0 0 0 4px rgba(138, 180, 248, 0.22);
  }

  .cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.6em;
  }
  .codigo {
    font-family: var(--fuente-marca);
    font-size: 0.95em;
    color: var(--gris-0);
  }
  .activa .codigo {
    color: var(--azul-300);
  }
  .estado {
    font-size: 0.72em;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--gris-500);
  }
  .activa .estado {
    padding: 0.2em 0.55em;
    border-radius: 999px;
    background: rgba(138, 180, 248, 0.16);
    color: var(--azul-300);
    font-weight: 700;
  }

  .meta {
    margin-top: 0.25em;
    font-size: 0.8em;
    color: var(--gris-500);
    font-variant-numeric: tabular-nums;
  }
  .activa .meta {
    color: var(--verde-300);
  }

  @keyframes subir {
    from {
      opacity: 0;
      transform: translateY(10px);
    }
  }
  @keyframes trazar {
    from {
      transform: scaleX(0);
      transform-origin: left;
    }
  }
  @keyframes pulsar {
    0%,
    100% {
      opacity: 0.55;
      transform: translateX(0);
    }
    50% {
      opacity: 1;
      transform: translateX(4px);
    }
  }
</style>
