<script lang="ts">
  // Adelanto de la vista operativa del CI: réplica animada y no interactiva alineada con web/
  // actual (TopBar con Cuerpo .xlsx y +N sin equipo, mapa a la izquierda con MaydayBanner arriba,
  // marcadores PM/RF, píldoras de oficiales D90 y badge ×N D93; panel derecho de 420 px con switch
  // Por Compañía / Por Cuadrilla y colores oficiales). Lienzo fijo de 1280 × 800.
  import { onMount } from 'svelte';
  import Beacon from './Beacon.svelte';
  import { topografia } from './topografia';
  import { BEACONS, COMPANIAS_DEMO, CUADRILLAS, SIN_EQUIPO_DEMO, type EstadoDemo } from './datos-demo';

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
    sinEquipo: SIN_EQUIPO_DEMO.length,
    dotacionTotal: BEACONS.length + SIN_EQUIPO_DEMO.length,
  };
  const enMayday = BEACONS.find((b) => b.estado === 'mayday')!;
  const cuadrillaMayday = CUADRILLAS.find((c) => c.id === enMayday.cuadrilla)!;
  const sinEquipoMayday = SIN_EQUIPO_DEMO.filter((s) => s.cuadrilla === cuadrillaMayday.id).length;
  const totalMaydayCuad = BEACONS.filter((b) => b.cuadrilla === cuadrillaMayday.id).length + sinEquipoMayday;

  const gruposCompania = COMPANIAS_DEMO.map((comp) => ({
    compania: comp,
    conEquipo: BEACONS.map((b, i) => ({ b, i })).filter(({ b }) => b.companiaId === comp.id),
    sinEquipo: SIN_EQUIPO_DEMO.filter((s) => s.companiaId === comp.id),
  }));

  // Grilla UTM del mapa: cada 50 unidades.
  const lineasX = Array.from({ length: 21 }, (_, i) => i * 50);
  const lineasY = Array.from({ length: 12 }, (_, i) => i * 50);
</script>

{#snippet icono(estado: EstadoDemo | 'sin_equipo')}
  <svg class="icono" viewBox="-8 -8 16 16" aria-hidden="true">
    {#if estado === 'ok'}
      <circle r="6" fill="var(--color-estado-ok-relleno)" />
    {:else if estado === 'sin_reporte'}
      <circle r="5" fill="none" stroke="var(--color-estado-sin-reporte-trazo)" stroke-width="2" stroke-dasharray="2.5 1.8" />
    {:else if estado === 'inmovil'}
      <polygon points="0,-6 7,6 -7,6" fill="var(--color-estado-alerta-relleno)" />
    {:else if estado === 'sin_equipo'}
      <circle r="5" fill="none" stroke="var(--gris-500)" stroke-width="1.8" />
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
      <span class="chip-cuerpo">CBP</span>
      <span class="incidente">Forestal · Sector Pelvín, Peñaflor</span>
      <span class="secundario">{duracion(9660 + tic)}</span>
      <span class="sombra">MODO SOMBRA · no decidir con este sistema</span>
    </div>
    <div class="der">
      <span class="chip chip-ok">{cuenta.ok} OK</span>
      <span class="chip chip-alerta">{cuenta.alerta} en alerta</span>
      <span class="chip chip-mayday">{cuenta.mayday} mayday</span>
      <span class="chip chip-sin-eq">+{cuenta.sinEquipo} sin equipo · Total {cuenta.dotacionTotal}</span>
      <span class="chip chip-ok"><span class="punto"></span>GW OK</span>
      <div class="paneles">
        <span class="panel-tab activo">Mapa</span>
        <span class="panel-tab">Personal</span>
        <span class="panel-tab">RF</span>
      </div>
    </div>
  </header>

  <div class="cuerpo">
    <div class="col-mapa">
      <section class="mayday">
        <div class="mayday-izq">
          <div class="mayday-rotulo">MAYDAY</div>
          <div class="mayday-texto">
            <div class="mayday-titulo">{enMayday.nombre} · {enMayday.id} · {cuadrillaMayday.id} {cuadrillaMayday.nombre}</div>
            <div class="mayday-pos">UTM 19H 321 870 E · 6 279 650 N · hace {reloj(42 + tic)}</div>
            <div class="mayday-extra">
              Cuadrilla {cuadrillaMayday.id} · {totalMaydayCuad} integrantes ({sinEquipoMayday} sin wearable) · Más cercanos: L. Torres 38 m · J. Soto 61 m
            </div>
          </div>
        </div>
        <div class="mayday-botones">
          <span class="boton boton-alarma">Reconocer</span>
          <span class="boton boton-secundario">Cerrar mayday</span>
        </div>
      </section>

      <div class="mapa">
        <svg viewBox="240 90 680 440" preserveAspectRatio="xMidYMid slice">
          {#each lineasX as x (x)}<line x1={x} y1="0" x2={x} y2="560" class="grilla" />{/each}
          {#each lineasY as y (y)}<line x1="0" y1={y} x2="1000" y2={y} class="grilla" />{/each}
          <path d={topo.curvas} class="curva" />
          <path d={topo.maestras} class="curva maestra" />
          {#each topo.quebradas as q, i (i)}<path d={q} class="quebrada" />{/each}
          <path d={topo.cauce} class="cauce" />

          <!-- Infraestructura (PM y Repetidor RF) -->
          <g transform="translate(462 392)">
            <polygon points="0,-10 10,0 0,10 -10,0" class="pm-rombo" />
            <text y="3" class="infra-txt-pm">PM</text>
          </g>
          <g transform="translate(528 242)">
            <rect x="-8" y="-8" width="16" height="16" rx="3" class="rf-caja" />
            <text y="3" class="infra-txt-rf">RF</text>
          </g>

          {#each BEACONS as b, i (b.id)}
            {#if b.codigoOficial}
              <g transform="translate({b.x} {b.y})">
                <rect x="-18" y="-11" width="36" height="22" rx="11" class="pildora-oficial" />
                <circle cx="-9" cy="0" r="4" fill="var(--color-estado-ok-relleno)" />
                <text x="5" y="3.5" class="oficial-txt">{b.codigoOficial}</text>
                {#if b.dotacionGrupo}
                  <rect x="14" y="-15" width="22" height="14" rx="7" class="badge-dotacion" />
                  <text x="25" y="-5" class="dotacion-txt">×{b.dotacionGrupo}</text>
                {/if}
              </g>
            {:else}
              <Beacon x={b.x} y={b.y} estado={b.estado} desfase={desfases[i]} etiqueta={b.nombre} />
            {/if}
          {/each}
        </svg>
        <div class="leyenda">
          <span class="fuerte">UTM 19H · WGS-84</span>
          <span>{@render icono('ok')} OK</span>
          <span>{@render icono('inmovil')} Inmóvil</span>
          <span>{@render icono('sin_reporte')} Sin reporte</span>
          <span>{@render icono('mayday')} Mayday</span>
          <span class="ley-of">● 42 Oficial</span>
          <span class="ley-dot">×5 Dotación</span>
        </div>
      </div>
    </div>

    <aside class="lista">
      <div class="lista-cabecera">
        <div class="switch">
          <span class="switch-tab activo">Por Compañía</span>
          <span class="switch-tab">Por Cuadrilla</span>
        </div>
        <span class="secundario">{cuenta.dotacionTotal} activos</span>
      </div>

      <div class="lista-cuerpo">
        {#each gruposCompania as g (g.compania.id)}
          <div class="compania-hdr" style:background={g.compania.colorHex}>
            <span>{g.compania.nombre}</span>
            <span>{g.conEquipo.length + g.sinEquipo.length}</span>
          </div>
          {#each g.conEquipo as { b, i } (b.id)}
            <div class="fila" class:fila-mayday={b.estado === 'mayday'}>
              <span class="fila-izq">
                {@render icono(b.estado)}
                {#if b.codigoOficial}
                  <span class="badge-radial" style:border-color={g.compania.colorHex}>{b.codigoOficial}</span>
                {:else if b.lider}
                  <span class="lider">★</span>
                {/if}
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
          {#each g.sinEquipo as s (s.id)}
            <div class="fila fila-sin-eq">
              <span class="fila-izq">
                {@render icono('sin_equipo')}
                <span class="nombre">{s.nombre}</span>
              </span>
              <span class="fila-der">
                <span class="insignia insignia-sin_eq">Sin equipo</span>
                <span class="contacto">—</span>
                <span class="desplegado">{duracion(s.desplegado + tic)}</span>
              </span>
            </div>
          {/each}
        {/each}
      </div>
    </aside>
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
    font-size: 13.5px;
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
    padding-right: 10px;
    background: var(--color-fondo-superficie);
    border-bottom: 1px solid var(--color-borde-suave);
  }
  .izq,
  .der {
    display: flex;
    align-items: center;
    gap: 8px;
    height: 100%;
  }
  .der {
    gap: 5px;
  }
  .franja {
    width: 8px;
    height: 100%;
    background: var(--color-identidad-institucional);
  }
  .chip-cuerpo {
    padding: 3px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 700;
    border: 1px solid var(--color-borde-suave);
    background: var(--color-fondo-superficie-alt);
    color: var(--color-texto-primario);
  }
  .incidente {
    font-weight: 700;
    font-size: 16px;
  }
  .sombra {
    padding: 3px 8px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 700;
    background: var(--color-estado-alerta-fondo);
    color: var(--color-estado-alerta-texto);
    border: 1px solid var(--color-estado-alerta-relleno);
  }
  .chip {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 7px;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 700;
    white-space: nowrap;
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
  .chip-sin-eq {
    background: var(--color-fondo-superficie-alt);
    color: var(--color-texto-secundario);
    border: 1px dashed var(--color-borde-suave);
  }
  .punto {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--color-estado-ok-relleno);
  }
  .paneles {
    display: flex;
    align-items: center;
    gap: 2px;
    padding: 2px;
    border-radius: 8px;
    border: 1px solid var(--color-borde-suave);
    background: var(--color-fondo-superficie-alt);
    margin-left: 2px;
  }
  .panel-tab {
    padding: 4px 8px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    color: var(--color-texto-secundario);
  }
  .panel-tab.activo {
    background: var(--color-accion-primaria);
    color: var(--color-accion-sobre-primaria);
  }

  /* Cuerpo partido: mapa a la izquierda (con banner mayday arriba) y lista de 420 px a la derecha */
  .cuerpo {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: 1fr 420px;
  }
  .col-mapa {
    min-height: 0;
    display: flex;
    flex-direction: column;
  }

  /* Banner de mayday sobre la columna del mapa */
  .mayday {
    margin: 10px 10px 0;
    padding: 11px 14px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    border-radius: 12px;
    background: var(--color-estado-mayday-fondo);
    border: 2.5px solid var(--color-estado-mayday-relleno);
    animation: mayday-pulse 0.65s ease-in-out infinite;
  }
  .mayday-izq {
    display: flex;
    align-items: center;
    gap: 12px;
    min-width: 0;
  }
  .mayday-rotulo {
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.03em;
    background: var(--color-estado-mayday-relleno);
    color: var(--color-estado-mayday-sobre-relleno);
    flex-shrink: 0;
  }
  .mayday-texto {
    color: var(--color-estado-mayday-texto);
    min-width: 0;
  }
  .mayday-titulo {
    font-size: 17px;
    font-weight: 700;
  }
  .mayday-pos {
    font-size: 13px;
    margin-top: 2px;
    font-variant-numeric: tabular-nums;
  }
  .mayday-extra {
    font-size: 11.5px;
    margin-top: 2px;
  }
  .mayday-botones {
    display: flex;
    flex-direction: column;
    gap: 6px;
    flex-shrink: 0;
  }
  .boton {
    padding: 6px 14px;
    border-radius: 8px;
    font-size: 13px;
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

  .mapa {
    flex: 1;
    min-height: 0;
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
  .pm-rombo {
    fill: var(--color-accion-primaria);
    stroke: var(--color-fondo-superficie);
    stroke-width: 1.5;
  }
  .infra-txt-pm {
    fill: var(--color-accion-sobre-primaria);
    font-size: 8px;
    font-weight: 700;
    text-anchor: middle;
  }
  .rf-caja {
    fill: var(--color-fondo-superficie);
    stroke: var(--color-accion-primaria);
    stroke-width: 1.5;
  }
  .infra-txt-rf {
    fill: var(--color-accion-primaria);
    font-size: 8px;
    font-weight: 700;
    text-anchor: middle;
  }
  .pildora-oficial {
    fill: var(--color-fondo-superficie);
    stroke: var(--color-estado-ok-relleno);
    stroke-width: 1.8;
  }
  .oficial-txt {
    fill: var(--color-texto-primario);
    font-size: 10px;
    font-weight: 700;
    text-anchor: middle;
  }
  .badge-dotacion {
    fill: var(--azul-800);
    stroke: var(--azul-300);
    stroke-width: 1;
  }
  .dotacion-txt {
    fill: var(--gris-0);
    font-size: 9px;
    font-weight: 700;
    text-anchor: middle;
  }
  .leyenda {
    display: flex;
    align-items: center;
    gap: 12px;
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
  .ley-of,
  .ley-dot {
    padding: 1px 6px;
    border-radius: 999px;
    border: 1px solid var(--color-borde-suave);
    font-size: 10px;
    font-weight: 700;
  }
  .fuerte {
    font-weight: 700;
    color: var(--color-texto-primario);
  }

  /* Columna derecha: PanelPersonal con switch Por Compañía | Por Cuadrilla */
  .lista {
    border-left: 1px solid var(--color-borde-suave);
    background: var(--color-fondo-superficie);
    display: flex;
    flex-direction: column;
    min-height: 0;
  }
  .lista-cabecera {
    padding: 7px 10px;
    border-bottom: 1px solid var(--color-borde-suave);
    background: var(--color-fondo-superficie-alt);
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .switch {
    display: inline-flex;
    padding: 2px;
    border-radius: 8px;
    border: 1px solid var(--color-borde-suave);
    background: var(--color-fondo-superficie);
  }
  .switch-tab {
    padding: 3px 10px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 700;
    color: var(--color-texto-secundario);
  }
  .switch-tab.activo {
    background: var(--color-accion-primaria);
    color: var(--color-accion-sobre-primaria);
  }
  .lista-cuerpo {
    flex: 1;
    overflow: hidden;
  }
  .compania-hdr {
    height: 28px;
    padding: 0 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;
    font-weight: 700;
    color: #fff;
  }
  .fila {
    height: 27px;
    padding: 0 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid color-mix(in srgb, var(--color-borde-suave) 40%, transparent);
  }
  .fila-sin-eq {
    background: color-mix(in srgb, var(--color-fondo-superficie-alt) 35%, transparent);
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
    gap: 7px;
  }
  .badge-radial {
    padding: 0 5px;
    border-radius: 4px;
    border: 1.5px solid var(--azul-300);
    background: var(--color-fondo-superficie-alt);
    font-size: 11px;
    font-weight: 700;
    color: var(--color-texto-primario);
  }
  .nombre {
    font-weight: 500;
  }
  .lider {
    font-size: 12px;
    font-weight: 700;
  }
  .icono {
    width: 13px;
    height: 13px;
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
    font-size: 10.5px;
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
  .insignia-sin_eq {
    border: 1px dashed var(--color-borde-suave);
    color: var(--color-texto-secundario);
  }
  .contacto,
  .desplegado {
    font-size: 12px;
    color: var(--color-texto-secundario);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }
  .contacto {
    width: 40px;
  }
  .desplegado {
    width: 54px;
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
