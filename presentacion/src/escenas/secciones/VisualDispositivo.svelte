<script lang="ts">
  // Sección 2 ("El dispositivo"): diagrama técnico isométrico SVG con inclinación interactiva al mouse
  // (inspirado en referencias/ejemplo de movimiento del modelo del prototipo.mp4), rótulos de partes
  // y selector de revisiones A / B / C.
  type ParteId = 'antena' | 'mayday' | 'selector' | 'nucleo' | 'bateria' | 'montaje';
  type RevisionId = 'A' | 'B' | 'C';

  interface Parte {
    id: ParteId;
    titulo: string;
    detalle: string;
  }

  const PARTES: Parte[] = [
    {
      id: 'antena',
      titulo: 'Antena LoRa 915 MHz',
      detalle: 'Banda ANZ, ≤ 27 dBm EIRP en terreno. Sin red celular; repetidores y gateway llevan el mensaje.',
    },
    {
      id: 'mayday',
      titulo: 'Botón Mayday protegido',
      detalle: 'Activación manteniendo 2 s (vibra al confirmarse); cancelación tras 5 s manteniendo 5 s. Nunca apaga el equipo.',
    },
    {
      id: 'selector',
      titulo: 'Selector tapado de 2 posiciones',
      detalle: 'Nodo wearable o infraestructura (gateway con USB de datos / repetidor sin él).',
    },
    {
      id: 'nucleo',
      titulo: 'Radio + GNSS + Acelerómetro',
      detalle: 'nRF52840 + SX1262, GNSS y detección de inmovilidad (150 s); avisa antes de un apagado térmico.',
    },
    {
      id: 'bateria',
      titulo: 'Energía ≥ 12 h + USB-C',
      detalle: 'Celda cilíndrica Li-ion protegida, con fusible térmico en serie. Interruptor tapado de encendido.',
    },
    {
      id: 'montaje',
      titulo: 'Carcasa IP67 y montaje externo',
      detalle: 'Pechera, arnés o mochila de hidratación, sin perforar ni modificar el EPP.',
    },
  ];

  const REVISIONES: Record<RevisionId, { nombre: string; rol: string; detalle: string }> = {
    A: {
      nombre: 'Rev A · Kit WisBlock',
      rol: 'Producto V1',
      detalle: 'RAK19007 + RAK4631 + GNSS RAK12501 + acelerómetro RAK1904. Carcasa impresa para ejercicios; incidentes reales solo en caja IP67.',
    },
    B: {
      nombre: 'Rev B · Base propia',
      rol: 'Roadmap v2.0',
      detalle: 'Base diseñada para los módulos WisBlock con respondedor UWB DWM3001C (V3).',
    },
    C: {
      nombre: 'Rev C · PCB integrada',
      rol: 'Trabajo futuro',
      detalle: 'Placa única integrada en KiCad (RAK4630, L76K, LIS3DH, barómetro, UWB) orientada a producto.',
    },
  };

  let rx = $state(0);
  let ry = $state(0);
  let gx = $state(50);
  let gy = $state(35);
  let parte = $state<ParteId>('mayday');
  let rev = $state<RevisionId>('A');

  const parteActual = $derived(PARTES.find((p) => p.id === parte)!);
  const revActual = $derived(REVISIONES[rev]);

  function mover(e: PointerEvent) {
    const el = e.currentTarget as HTMLElement;
    const r = el.getBoundingClientRect();
    const nx = (e.clientX - r.left) / r.width;
    const ny = (e.clientY - r.top) / r.height;
    ry = (nx - 0.5) * 18;
    rx = (0.5 - ny) * 14;
    gx = Math.round(nx * 100);
    gy = Math.round(ny * 100);
  }
  function soltar() {
    rx = 0;
    ry = 0;
    gx = 50;
    gy = 35;
  }
</script>

<div class="escena-dispositivo">
  <div class="escenario" role="presentation" onpointermove={mover} onpointerleave={soltar}>
    <div class="pista" aria-hidden="true">Mueve el cursor para inclinar el nodo</div>
    <div class="modelo" style:--rx="{rx.toFixed(2)}deg" style:--ry="{ry.toFixed(2)}deg" style:--gx="{gx}%" style:--gy="{gy}%">
      <svg viewBox="0 0 560 390" class="nodo-svg" role="img" aria-label="Diagrama técnico del nodo LoRa Beacon">
        <defs>
          <linearGradient id="cuerpoGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stop-color="#272e3a" />
            <stop offset="50%" stop-color="#141820" />
            <stop offset="100%" stop-color="#0b0e13" />
          </linearGradient>
          <linearGradient id="cantoGrad" x1="0%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stop-color="#353f4f" />
            <stop offset="100%" stop-color="#12161c" />
          </linearGradient>
          <radialGradient id="brillo" cx={gx + '%'} cy={gy + '%'} r="65%">
            <stop offset="0%" stop-color="rgba(255,255,255,0.22)" />
            <stop offset="55%" stop-color="rgba(138,180,248,0.06)" />
            <stop offset="100%" stop-color="rgba(0,0,0,0)" />
          </radialGradient>
        </defs>

        <!-- Sombra proyectada -->
        <ellipse cx="275" cy="346" rx="135" ry="22" fill="rgba(0,0,0,0.6)" />

        <!-- Antena LoRa 915 MHz -->
        <g
          class="pieza"
          class:activa={parte === 'antena'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'antena')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'antena')}
        >
          <rect x="332" y="28" width="18" height="84" rx="8" fill="#1e242f" stroke="#475569" stroke-width="1.5" />
          <rect x="329" y="96" width="24" height="16" rx="3" fill="#334155" stroke="#64748b" stroke-width="1.2" />
          <circle cx="341" cy="36" r="4" fill="var(--azul-300)" opacity="0.8" />
        </g>

        <!-- Carcasa IP67 isométrica -->
        <g
          class="pieza"
          class:activa={parte === 'montaje'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'montaje')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'montaje')}
        >
          <!-- Canto inferior/lateral 3D -->
          <path d="M 160 116 L 160 302 Q 160 322 180 322 L 352 322 Q 374 322 384 306 L 398 286 L 398 112 Z" fill="url(#cantoGrad)" stroke="#2c3442" stroke-width="1.5" />
          <!-- Tapa frontal -->
          <rect x="172" y="102" width="214" height="206" rx="22" fill="url(#cuerpoGrad)" stroke="#475569" stroke-width="2" />
          <!-- Reflejo especular dinámico -->
          <rect x="172" y="102" width="214" height="206" rx="22" fill="url(#brillo)" pointer-events="none" />
          <!-- Orejas de montaje sin modificar EPP -->
          <rect x="148" y="150" width="24" height="44" rx="6" fill="#1b2029" stroke="#3f4a5c" stroke-width="1.5" />
          <rect x="155" y="160" width="9" height="24" rx="3" fill="#090b0f" />
          <rect x="148" y="220" width="24" height="44" rx="6" fill="#1b2029" stroke="#3f4a5c" stroke-width="1.5" />
          <rect x="155" y="230" width="9" height="24" rx="3" fill="#090b0f" />
        </g>

        <!-- Ventana interna: PCB + sensores + batería -->
        <g
          class="pieza"
          class:activa={parte === 'nucleo'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'nucleo')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'nucleo')}
        >
          <rect x="192" y="122" width="174" height="108" rx="10" fill="#0f151f" stroke="#2c3a4f" stroke-width="1.2" />
          <!-- PCB WisBlock / Rev B -->
          <rect x="204" y="132" width="98" height="86" rx="5" fill="#12261c" stroke="var(--verde-300)" stroke-opacity="0.45" stroke-width="1.2" />
          <rect x="216" y="144" width="34" height="28" rx="3" fill="#1f2937" stroke="#64748b" stroke-width="1" />
          <text x="233" y="161" class="pcb-txt">LoRa</text>
          <rect x="258" y="144" width="32" height="24" rx="3" fill="#1f2937" stroke="#64748b" stroke-width="1" />
          <text x="274" y="159" class="pcb-txt">GNSS</text>
          <rect x="216" y="180" width="74" height="24" rx="3" fill="#17202e" stroke="#475569" stroke-width="1" />
          <text x="253" y="195" class="pcb-txt">ACC · TEMP {rev !== 'A' ? '· UWB' : ''}</text>
        </g>

        <!-- Batería -->
        <g
          class="pieza"
          class:activa={parte === 'bateria'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'bateria')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'bateria')}
        >
          <rect x="310" y="132" width="44" height="86" rx="5" fill="#1e293b" stroke="var(--azul-300)" stroke-opacity="0.55" stroke-width="1.2" />
          <text x="332" y="172" class="pcb-txt">{rev === 'A' ? 'Li-ion' : 'LiFe'}</text>
          <text x="332" y="186" class="pcb-txt">≥12h</text>
          <!-- Puerto USB-C inferior -->
          <rect x="262" y="294" width="34" height="10" rx="4" fill="#090b0f" stroke="#64748b" stroke-width="1.2" />
        </g>

        <!-- Botón de Mayday protegido -->
        <g
          class="pieza"
          class:activa={parte === 'mayday'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'mayday')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'mayday')}
        >
          <circle cx="242" cy="264" r="24" fill="#231215" stroke="#5c2026" stroke-width="2" />
          <circle cx="242" cy="264" r="16" fill="var(--color-estado-mayday-relleno)" stroke="#fca5a5" stroke-width="1.5" />
          <text x="242" y="268" class="btn-txt">SOS</text>
          <!-- LED de estado -->
          <circle cx="204" cy="264" r="4.5" fill="var(--verde-300)" />
        </g>

        <!-- Selector físico de 2 posiciones -->
        <g
          class="pieza"
          class:activa={parte === 'selector'}
          role="button"
          tabindex="0"
          onclick={() => (parte = 'selector')}
          onkeydown={(e) => e.key === 'Enter' && (parte = 'selector')}
        >
          <rect x="296" y="246" width="60" height="34" rx="6" fill="#0e1218" stroke="#475569" stroke-width="1.5" />
          <rect x="301" y="251" width="24" height="24" rx="4" fill="var(--azul-300)" />
          <text x="342" y="266" class="pcb-txt">N|I</text>
        </g>

        <!-- Líneas guía a rótulos -->
        <g class="guias" pointer-events="none">
          <polyline points="350,55 415,44 435,44" class:guia-activa={parte === 'antena'} />
          <text x="442" y="48" class:lbl-activo={parte === 'antena'}>Antena 915 MHz</text>

          <polyline points="354,162 415,152 435,152" class:guia-activa={parte === 'bateria'} />
          <text x="442" y="156" class:lbl-activo={parte === 'bateria'}>Batería ≥ 12 h</text>

          <polyline points="356,263 415,263 435,263" class:guia-activa={parte === 'selector'} />
          <text x="442" y="267" class:lbl-activo={parte === 'selector'}>Selector 2 pos.</text>

          <polyline points="204,168 125,134 105,134" class:guia-activa={parte === 'nucleo'} />
          <text x="98" y="138" text-anchor="end" class:lbl-activo={parte === 'nucleo'}>Sensores y LoRa</text>

          <polyline points="218,264 125,264 105,264" class:guia-activa={parte === 'mayday'} />
          <text x="98" y="268" text-anchor="end" class:lbl-activo={parte === 'mayday'}>Mayday (2 s)</text>

          <polyline points="148,185 110,205 98,205" class:guia-activa={parte === 'montaje'} />
          <text x="92" y="209" text-anchor="end" class:lbl-activo={parte === 'montaje'}>IP67 · Sin EPP</text>
        </g>
      </svg>
    </div>
  </div>

  <div class="ficha">
    <div class="detalle-parte">
      <div class="chips-partes">
        {#each PARTES as p (p.id)}
          <button type="button" class:activo={p.id === parte} onclick={() => (parte = p.id)}>{p.titulo.split(' ')[0]}</button>
        {/each}
      </div>
      <strong>{parteActual.titulo}</strong>
      <p>{parteActual.detalle}</p>
    </div>

    <div class="revisiones">
      <div class="tabs-rev" role="tablist" aria-label="Revisiones de hardware">
        {#each ['A', 'B', 'C'] as RevisionId[] as r (r)}
          <button type="button" role="tab" aria-selected={rev === r} class:activo={rev === r} onclick={() => (rev = r)}>
            Rev {r}
          </button>
        {/each}
      </div>
      <div class="rev-cuerpo">
        <div class="rev-tit">
          <strong>{revActual.nombre}</strong>
          <span>{revActual.rol}</span>
        </div>
        <p>{revActual.detalle}</p>
      </div>
    </div>
  </div>
</div>

<style>
  .escena-dispositivo {
    display: grid;
    gap: 1.1em;
    width: 100%;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .escenario {
    position: relative;
    border-radius: 12px;
    border: 1px solid #1b212c;
    background: radial-gradient(ellipse 75% 75% at 50% 45%, #0c121d 0%, #050608 100%);
    padding: 0.8em 1em 0.4em;
    perspective: 1200px;
    overflow: hidden;
  }

  .pista {
    position: absolute;
    right: 1.2em;
    top: 0.9em;
    font-size: 0.74em;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--gris-500);
    pointer-events: none;
  }

  .modelo {
    transform: rotateX(var(--rx, 0deg)) rotateY(var(--ry, 0deg));
    transition: transform 0.22s cubic-bezier(0.2, 0.7, 0.2, 1);
    transform-style: preserve-3d;
  }

  .nodo-svg {
    display: block;
    width: 100%;
    max-height: 36vh;
  }

  .pieza {
    cursor: pointer;
    outline: none;
    transition: opacity 0.2s ease, filter 0.2s ease;
  }
  .pieza:hover,
  .pieza.activa {
    filter: drop-shadow(0 0 10px rgba(138, 180, 248, 0.35));
  }

  .pcb-txt {
    fill: var(--gris-300);
    font-family: var(--fuente-texto);
    font-size: 9px;
    font-weight: 700;
    text-anchor: middle;
    pointer-events: none;
  }
  .btn-txt {
    fill: var(--gris-0);
    font-family: var(--fuente-texto);
    font-size: 10px;
    font-weight: 700;
    text-anchor: middle;
    pointer-events: none;
  }

  .guias polyline {
    fill: none;
    stroke: #334155;
    stroke-width: 1.2;
    transition: stroke 0.2s ease;
  }
  .guias polyline.guia-activa {
    stroke: var(--azul-300);
    stroke-width: 1.8;
  }
  .guias text {
    fill: var(--gris-500);
    font-family: var(--fuente-texto);
    font-size: 11px;
    font-weight: 500;
    transition: fill 0.2s ease;
  }
  .guias text.lbl-activo {
    fill: var(--azul-300);
    font-weight: 700;
  }

  .ficha {
    display: grid;
    grid-template-columns: 1.15fr 1fr;
    gap: 1em;
  }

  .detalle-parte,
  .revisiones {
    padding: 1em 1.2em;
    border-radius: 10px;
    border: 1px solid #1e242d;
    background: #0b0e14;
    display: grid;
    gap: 0.45em;
    align-content: start;
  }

  .chips-partes,
  .tabs-rev {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4em;
    margin-bottom: 0.2em;
  }

  button {
    font: inherit;
    font-size: 0.76em;
    padding: 0.28em 0.7em;
    border-radius: 999px;
    border: 1px solid #262e3a;
    background: #10141c;
    color: var(--gris-300);
    cursor: pointer;
    transition: border-color 0.2s ease, background 0.2s ease, color 0.2s ease;
  }
  button:hover {
    border-color: var(--azul-300);
    color: var(--gris-0);
  }
  button.activo {
    background: rgba(138, 180, 248, 0.16);
    border-color: var(--azul-300);
    color: var(--azul-300);
    font-weight: 700;
  }

  strong {
    color: var(--gris-0);
    font-size: 0.98em;
  }
  p {
    margin: 0;
    color: var(--gris-300);
    font-size: 0.88em;
    line-height: 1.4;
  }
  .rev-tit {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.6em;
  }
  .rev-tit span {
    font-size: 0.75em;
    color: var(--azul-300);
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
</style>
