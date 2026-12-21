<script lang="ts">
  // Sección 3 ("Cómo funciona"): un beacon sobre el mapa topográfico recorriendo los 6 estados en
  // orden con las formas exactas de web/src/lib/map/Mapa.svelte y los tiempos de la Tabla 4.1.
  import { onMount } from 'svelte';
  import Beacon from '../../lib/Beacon.svelte';
  import type { EstadoDemo } from '../../lib/datos-demo';
  import { topografia, MAPA_ANCHO, MAPA_ALTO } from '../../lib/topografia';

  interface Paso {
    estado: EstadoDemo;
    etiqueta: string;
    umbral: string;
    titulo: string;
    descripcion: string;
    enTablet: string;
  }

  const PASOS: Paso[] = [
    {
      estado: 'ok',
      etiqueta: 'OK',
      umbral: 'Latido · 60 s',
      titulo: 'Operando normal',
      descripcion: 'Emite posición y batería sin que el bombero haga nada.',
      enTablet: 'Círculo verde. Edad de último contacto se reinicia en cada paquete.',
    },
    {
      estado: 'sin_reporte',
      etiqueta: 'Sin reporte',
      umbral: '135 s sin latidos',
      titulo: 'Pérdida de enlace o cobertura',
      descripcion: 'Tras 2 latidos perdidos + 15 s de gracia (K_latido × T_latido + T_gracia).',
      enTablet: 'Círculo punteado gris. Avisa posible sombra de radio o nodo apagado.',
    },
    {
      estado: 'inmovil',
      etiqueta: 'Inmóvil',
      umbral: '150 s quieto',
      titulo: 'Alerta de inmovilidad',
      descripcion: 'El acelerómetro no detecta movimiento durante T_inmóvil.',
      enTablet: 'Triángulo ámbar con onda lenta. Prioriza verificación con el líder.',
    },
    {
      estado: 'termica',
      etiqueta: 'Apagado térmico',
      umbral: 'Antes del corte',
      titulo: 'Apagado por calor',
      descripcion: 'El equipo se recalienta y avisa antes de que el fusible térmico corte la batería.',
      enTablet: 'Aviso ámbar (no es mayday): controlar al bombero por radio.',
    },
    {
      estado: 'mayday',
      etiqueta: 'MAYDAY',
      umbral: 'Botón 2 s',
      titulo: 'Alarma prioritaria de emergencia',
      descripcion: 'Envío directo al gateway con confirmación + copia de respaldo en malla (< 10 s).',
      enTablet: 'Banner rojo prioritario + beep + círculo rojo pulsante con vecinos cercanos.',
    },
    {
      estado: 'cancelado_bombero',
      etiqueta: 'Cancelado',
      umbral: 'Botón 5 s (tras 5 s)',
      titulo: 'Cancelado por el bombero',
      descripcion: 'Pasados 5 s de bloqueo, el bombero puede cancelar manteniendo el botón 5 s.',
      enTablet: 'Círculo rojo punteado. Solo el CI cierra con "Emergencia superada".',
    },
  ];

  const topo = topografia();
  let indice = $state(0);
  let pausado = $state(false);
  const paso = $derived(PASOS[indice]);

  onMount(() => {
    const id = window.setInterval(() => {
      if (!pausado) indice = (indice + 1) % PASOS.length;
    }, 4400);
    return () => clearInterval(id);
  });

  function elegir(i: number) {
    indice = i;
    pausado = true;
  }
</script>

<div class="escena-funciona">
  <div class="visor-mapa">
    <svg viewBox="220 110 560 330" preserveAspectRatio="xMidYMid slice" class="svg-mapa" aria-hidden="true">
      <path d={topo.curvas} class="curva" />
      <path d={topo.maestras} class="curva maestra" />
      {#each topo.quebradas as q, i (i)}<path d={q} class="quebrada" />{/each}
      <path d={topo.cauce} class="cauce" />
      <polyline points="430,295 462,276 495,268 518,258" class="rastro rastro-{paso.estado}" />
      <Beacon x={518} y={258} estado={paso.estado} etiqueta="LB-07 · R. Fuentes" />
    </svg>

    <div class="telemetria">
      <div class="tel-cabecera">
        <span class="badge badge-{paso.estado}">{paso.etiqueta}</span>
        <span class="umbral">{paso.umbral}</span>
      </div>
      <h3>{paso.titulo}</h3>
      <p>{paso.descripcion}</p>
      <div class="tablet-nota"><span>En la tablet del CI:</span> {paso.enTablet}</div>
    </div>
  </div>

  <div class="controles">
    <div class="linea-pasos" role="tablist" aria-label="Estados del beacon">
      {#each PASOS as p, i (p.estado)}
        <button type="button" role="tab" aria-selected={i === indice} class:activo={i === indice} onclick={() => elegir(i)}>
          <span class="num">0{i + 1}</span>
          <span class="nom">{p.etiqueta}</span>
          <span class="sub">{p.umbral}</span>
        </button>
      {/each}
    </div>
    <button type="button" class="btn-auto" onclick={() => (pausado = !pausado)}>
      {pausado ? '▶ Auto' : '❚❚ Pausa'}
    </button>
  </div>
</div>

<style>
  .escena-funciona {
    display: grid;
    gap: 1em;
    width: 100%;
    text-transform: none;
    letter-spacing: 0.01em;
  }

  .visor-mapa {
    position: relative;
    height: 41vh;
    min-height: 290px;
    border-radius: 12px;
    border: 1px solid var(--color-borde-suave);
    background: var(--mapa-fondo);
    overflow: hidden;
  }

  .svg-mapa {
    width: 100%;
    height: 100%;
    display: block;
  }
  .curva {
    fill: none;
    stroke: var(--mapa-curva);
    stroke-width: 1.2;
  }
  .curva.maestra {
    stroke-width: 2;
  }
  .quebrada {
    fill: none;
    stroke: var(--mapa-quebrada);
    stroke-width: 1.8;
    stroke-dasharray: 6 4;
  }
  .cauce {
    fill: none;
    stroke: var(--mapa-quebrada);
    stroke-width: 4.5;
    stroke-linecap: round;
  }
  .rastro {
    fill: none;
    stroke: var(--color-estado-ok-relleno);
    stroke-width: 2.2;
    stroke-dasharray: 5 3;
    opacity: 0.7;
  }
  .rastro-sin_reporte {
    stroke: var(--color-estado-sin-reporte-trazo);
  }
  .rastro-inmovil,
  .rastro-termica {
    stroke: var(--color-estado-alerta-relleno);
  }
  .rastro-mayday,
  .rastro-cancelado_bombero {
    stroke: var(--color-estado-mayday-relleno);
  }

  .telemetria {
    position: absolute;
    left: 1em;
    bottom: 1em;
    right: 1em;
    padding: 1em 1.2em;
    border-radius: 10px;
    background: rgba(10, 12, 16, 0.9);
    border: 1px solid #262e3a;
    backdrop-filter: blur(8px);
    display: grid;
    gap: 0.35em;
  }

  .tel-cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1em;
  }

  .badge {
    padding: 0.2em 0.65em;
    border-radius: 4px;
    font-size: 0.76em;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .badge-ok {
    background: var(--color-estado-ok-fondo);
    color: var(--color-estado-ok-texto);
  }
  .badge-sin_reporte {
    border: 1px dashed var(--color-estado-sin-reporte-trazo);
    color: var(--color-estado-sin-reporte-texto);
  }
  .badge-inmovil,
  .badge-termica {
    background: var(--color-estado-alerta-relleno);
    color: var(--color-estado-alerta-sobre-relleno);
  }
  .badge-mayday {
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
  }
  .badge-cancelado_bombero {
    border: 1px dashed var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-texto);
  }

  .umbral {
    font-size: 0.85em;
    font-weight: 700;
    color: var(--azul-300);
    font-variant-numeric: tabular-nums;
  }

  h3 {
    margin: 0;
    font-size: 1.08em;
    color: var(--gris-0);
  }
  p {
    margin: 0;
    font-size: 0.88em;
    color: var(--gris-300);
    line-height: 1.4;
  }
  .tablet-nota {
    font-size: 0.82em;
    color: var(--gris-300);
  }
  .tablet-nota span {
    color: var(--gris-500);
    font-weight: 700;
  }

  .controles {
    display: flex;
    align-items: stretch;
    gap: 0.6em;
  }
  .linea-pasos {
    flex: 1;
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 0.45em;
  }
  button {
    font: inherit;
    color: inherit;
    background: #0b0e14;
    border: 1px solid #1e242d;
    border-radius: 8px;
    padding: 0.55em 0.6em;
    cursor: pointer;
    text-align: left;
    display: grid;
    gap: 0.15em;
    transition: border-color 0.2s ease, background 0.2s ease;
  }
  button:hover {
    border-color: #3a4659;
  }
  button.activo {
    border-color: var(--azul-300);
    background: rgba(138, 180, 248, 0.12);
  }
  .num {
    font-size: 0.7em;
    color: var(--gris-500);
    font-variant-numeric: tabular-nums;
  }
  .nom {
    font-size: 0.82em;
    font-weight: 700;
    color: var(--gris-0);
  }
  .sub {
    font-size: 0.7em;
    color: var(--gris-500);
  }
  .activo .sub {
    color: var(--azul-300);
  }
  .btn-auto {
    flex: none;
    display: grid;
    place-items: center;
    padding: 0 1em;
    font-size: 0.78em;
    color: var(--gris-300);
  }
</style>
