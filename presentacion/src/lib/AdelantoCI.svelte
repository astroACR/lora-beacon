<script lang="ts">
  // Adelanto de la vista operativa del CI: una réplica animada y no interactiva, hecha con los mismos
  // tokens, formas y textos que web/ (TopBar, MaydayBanner, FirefighterRow, MapaGrilla), con datos de
  // demostración. Lienzo fijo de 1280 × 800; quien lo usa lo escala.
  import { onMount } from 'svelte';
  import Beacon from './Beacon.svelte';
  import { topografia } from './topografia';
  import { BEACONS, CUADRILLAS, type EstadoDemo } from './datos-demo';

  const topo = topografia();
  const desfases = BEACONS.map((_, i) => (i * 0.53) % 3.2);
  // Cada cuánto "reporta" cada nodo (s): el último contacto sube y vuelve a cero.
  const periodos = BEACONS.map((_, i) => 14 + ((i * 7) % 17));

  let tic = $state(0);
  onMount(() => {
    const id = window.setInterval(() => tic++, 1000);
    return () => clearInterval(id);
  });

  function contacto(i: number): number {
    const b = BEACONS[i];
    if (b.estado === 'sin_reporte') return b.contacto + tic;
    if (b.estado === 'mayday') return (b.contacto + tic) % 4;
    return (b.contacto + tic) % periodos[i];
  }
  const edad = (s: number) => (s < 60 ? `${s} s` : `${Math.floor(s / 60)} min`);
  const duracion = (s: number) => `${Math.floor(s / 3600)} h ${String(Math.floor((s % 3600) / 60)).padStart(2, '0')}`;
  const reloj = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

  const cuenta = {
    ok: BEACONS.filter((b) => b.estado === 'ok').length,
    alerta: BEACONS.filter((b) => b.estado === 'inmovil' || b.estado === 'sin_reporte').length,
    mayday: BEACONS.filter((b) => b.estado === 'mayday').length,
  };
  const enMayday = BEACONS.find((b) => b.estado === 'mayday')!;
  const cuadrillaMayday = CUADRILLAS.find((c) => c.id === enMayday.cuadrilla)!;

  // Grilla UTM del mapa: cada 50 unidades.
  const lineasX = Array.from({ length: 21 }, (_, i) => i * 50);
  const lineasY = Array.from({ length: 12 }, (_, i) => i * 50);
</script>

{#snippet icono(estado: EstadoDemo)}
  <svg class="icono" viewBox="-8 -8 16 16" aria-hidden="true">
    {#if estado === 'ok'}
      <circle r="6" fill="var(--color-estado-ok-relleno)" />
    {:else if estado === 'sin_reporte'}
      <circle r="5" fill="none" stroke="var(--color-estado-sin-reporte-trazo)" stroke-width="2" stroke-dasharray="2.5 1.8" />
    {:else if estado === 'inmovil'}
      <polygon points="0,-6 7,6 -7,6" fill="var(--color-estado-alerta-relleno)" />
    {:else}
      <circle r="7" fill="var(--color-estado-mayday-relleno)" class="ping" />
      <circle r="6" fill="var(--color-estado-mayday-relleno)" />
    {/if}
  </svg>
{/snippet}

<div class="ci" aria-hidden="true">
  <header class="barra">
    <div class="izq">
      <div class="franja"></div>
      <span class="incidente">Incendio forestal · Quebrada Honda</span>
      <span class="secundario">{duracion(9660 + tic)}</span>
      <span class="sombra">MODO SOMBRA · no decidir con este sistema</span>
    </div>
    <div class="der">
      <span class="chip chip-ok">{cuenta.ok} OK</span>
      <span class="chip chip-alerta">{cuenta.alerta} en alerta</span>
      <span class="chip chip-mayday">{cuenta.mayday} mayday</span>
      <span class="chip chip-ok"><span class="punto"></span>Gateway conectado</span>
    </div>
  </header>

  <section class="mayday">
    <div class="mayday-izq">
      <div class="mayday-rotulo">MAYDAY</div>
      <div class="mayday-texto">
        <div class="mayday-titulo">{enMayday.nombre} · {enMayday.id} · {cuadrillaMayday.id} {cuadrillaMayday.nombre}</div>
        <div class="mayday-pos">UTM 19H 312 405 E · 6 342 118 N · hace {reloj(42 + tic)}</div>
        <div class="mayday-extra">Activado 14:32:08 · Más cercanos: L. Torres 38 m · J. Soto 61 m</div>
      </div>
    </div>
    <div class="mayday-botones">
      <span class="boton boton-alarma">Reconocer</span>
      <span class="boton boton-secundario">Cerrar mayday</span>
    </div>
  </section>

  <div class="cuerpo">
    <div class="lista">
      {#each CUADRILLAS as c (c.id)}
        {@const miembros = BEACONS.map((b, i) => ({ b, i })).filter(({ b }) => b.cuadrilla === c.id)}
        <div class="cuadrilla">
          <span>{c.id} · {c.nombre}</span>
          <span class="secundario">{miembros.length} · {duracion(miembros[0].b.desplegado + tic)}</span>
        </div>
        {#each miembros as { b, i } (b.id)}
          <div class="fila" class:fila-mayday={b.estado === 'mayday'}>
            <span class="fila-izq">
              {@render icono(b.estado)}
              {#if b.lider}<span class="lider">★</span>{/if}
              <span class="nombre">{b.nombre}</span>
            </span>
            <span class="fila-der">
              {#if b.estado !== 'ok'}
                <span class="insignia insignia-{b.estado}">{b.estado === 'mayday' ? 'MAYDAY' : b.estado === 'inmovil' ? 'Inmóvil' : 'Sin reporte'}</span>
              {/if}
              <span class="contacto">{edad(contacto(i))}</span>
              <span class="desplegado">{duracion(b.desplegado + tic)}</span>
            </span>
          </div>
        {/each}
      {/each}
    </div>

    <div class="mapa">
      <svg viewBox="240 90 680 440" preserveAspectRatio="xMidYMid slice">
        {#each lineasX as x (x)}<line x1={x} y1="0" x2={x} y2="560" class="grilla" />{/each}
        {#each lineasY as y (y)}<line x1="0" y1={y} x2="1000" y2={y} class="grilla" />{/each}
        <path d={topo.curvas} class="curva" />
        <path d={topo.maestras} class="curva maestra" />
        {#each topo.quebradas as q, i (i)}<path d={q} class="quebrada" />{/each}
        <path d={topo.cauce} class="cauce" />
        {#each BEACONS as b, i (b.id)}
          <Beacon x={b.x} y={b.y} estado={b.estado} desfase={desfases[i]} etiqueta={b.nombre} />
        {/each}
      </svg>
      <div class="leyenda">
        <span class="fuerte">UTM 19H · WGS-84</span>
        <span>{@render icono('ok')} OK</span>
        <span>{@render icono('inmovil')} Inmóvil</span>
        <span>{@render icono('sin_reporte')} Sin reporte</span>
        <span>{@render icono('mayday')} Mayday</span>
      </div>
    </div>
  </div>
</div>

<style>
  .ci {
    width: 1280px;
    height: 800px;
    display: flex;
    flex-direction: column;
    background: var(--color-fondo-lienzo);
    color: var(--color-texto-primario);
    font-family: var(--fuente-texto);
    font-size: 14px;
    overflow: hidden;
  }
  .secundario {
    color: var(--color-texto-secundario);
    font-variant-numeric: tabular-nums;
  }

  /* Barra superior (TopBar) */
  .barra {
    height: 56px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding-right: 12px;
    background: var(--color-fondo-superficie);
    border-bottom: 1px solid var(--color-borde-suave);
  }
  .izq,
  .der {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 100%;
  }
  .der {
    gap: 6px;
  }
  .franja {
    width: 8px;
    height: 100%;
    background: var(--color-identidad-institucional);
  }
  .incidente {
    font-weight: 700;
    font-size: 18px;
  }
  .sombra {
    padding: 4px 10px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 700;
    background: var(--color-estado-alerta-fondo);
    color: var(--color-estado-alerta-texto);
    border: 1px solid var(--color-estado-alerta-relleno);
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 4px;
    font-size: 12px;
    font-weight: 700;
  }
  .chip-ok {
    background: var(--color-estado-ok-fondo);
    color: var(--color-estado-ok-texto);
  }
  .chip-alerta {
    background: var(--color-fondo-superficie-alt);
    border: 1px solid var(--color-borde-suave);
  }
  .chip-mayday {
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
  }
  .punto {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--color-estado-ok-relleno);
  }

  /* Banner de mayday (MaydayBanner), con el mismo parpadeo de 0,65 s que la interfaz */
  .mayday {
    margin: 10px 10px 0;
    padding: 14px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    border-radius: 12px;
    background: var(--color-estado-mayday-fondo);
    border: 2.5px solid var(--color-estado-mayday-relleno);
    animation: mayday-pulse 0.65s ease-in-out infinite;
  }
  .mayday-izq {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .mayday-rotulo {
    padding: 8px 16px;
    border-radius: 8px;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: 0.03em;
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
  }
  .mayday-texto {
    color: var(--color-estado-mayday-texto);
  }
  .mayday-titulo {
    font-size: 22px;
    font-weight: 700;
  }
  .mayday-pos {
    font-size: 15px;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }
  .mayday-extra {
    font-size: 12px;
    margin-top: 2px;
  }
  .mayday-botones {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .boton {
    padding: 8px 20px;
    border-radius: 8px;
    font-size: 15px;
    font-weight: 700;
    text-align: center;
  }
  .boton-alarma {
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
  }
  .boton-secundario {
    background: var(--color-fondo-superficie-alt);
    border: 1px solid var(--color-borde-suave);
  }

  /* Cuerpo: lista de personal y mapa */
  .cuerpo {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 420px 1fr;
  }
  .lista {
    margin: 10px 0 10px 10px;
    border: 1px solid var(--color-borde-suave);
    border-radius: 12px;
    background: var(--color-fondo-superficie);
    overflow: hidden;
  }
  .cuadrilla {
    display: flex;
    justify-content: space-between;
    padding: 8px 12px 6px;
    font-size: 13px;
    font-weight: 700;
    background: var(--color-fondo-superficie-alt);
    border-bottom: 1px solid var(--color-borde-suave);
  }
  .fila {
    height: 28px;
    padding: 0 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid color-mix(in srgb, var(--color-borde-suave) 40%, transparent);
  }
  .fila-mayday {
    background: var(--color-estado-mayday-fondo);
  }
  .fila-mayday .nombre {
    font-weight: 700;
    color: var(--color-estado-mayday-texto);
  }
  .fila-izq,
  .fila-der {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .nombre {
    font-weight: 500;
  }
  .lider {
    font-size: 12px;
    font-weight: 700;
  }
  .icono {
    width: 14px;
    height: 14px;
    overflow: visible;
  }
  .ping {
    transform-box: fill-box;
    transform-origin: center;
    animation: ping 1s cubic-bezier(0, 0, 0.2, 1) infinite;
  }
  .insignia {
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 700;
  }
  .insignia-mayday {
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
  }
  .insignia-inmovil {
    background: var(--color-estado-alerta-relleno);
    color: var(--color-estado-alerta-sobre-relleno);
  }
  .insignia-sin_reporte {
    border: 1px dashed var(--color-estado-sin-reporte-trazo);
    color: var(--color-estado-sin-reporte-texto);
  }
  .contacto,
  .desplegado {
    font-size: 13px;
    color: var(--color-texto-secundario);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .contacto {
    width: 44px;
  }
  .desplegado {
    width: 58px;
  }

  .mapa {
    margin: 10px;
    border: 1px solid var(--color-borde-suave);
    border-radius: 12px;
    background: var(--mapa-fondo);
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }
  .mapa svg {
    flex: 1;
    min-height: 0;
    width: 100%;
  }
  .grilla {
    stroke: var(--mapa-grilla);
    stroke-width: 0.8;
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
    stroke-width: 2;
    stroke-dasharray: 6 4;
  }
  .cauce {
    fill: none;
    stroke: var(--mapa-quebrada);
    stroke-width: 5;
    stroke-linecap: round;
  }
  .leyenda {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 6px 12px;
    font-size: 11px;
    color: var(--color-texto-secundario);
    background: color-mix(in srgb, var(--color-fondo-superficie) 95%, transparent);
    border-top: 1px solid var(--color-borde-suave);
  }
  .leyenda span {
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }
  .leyenda .icono {
    width: 10px;
    height: 10px;
  }
  .fuerte {
    font-weight: 700;
    color: var(--color-texto-primario);
  }

  @keyframes mayday-pulse {
    0%,
    100% {
      border-color: var(--color-estado-mayday-relleno);
      box-shadow: 0 0 0 2px var(--color-estado-mayday-relleno);
    }
    50% {
      border-color: transparent;
      box-shadow: 0 0 0 0 transparent;
    }
  }
  @keyframes ping {
    75%,
    100% {
      transform: scale(2);
      opacity: 0;
    }
  }
</style>
