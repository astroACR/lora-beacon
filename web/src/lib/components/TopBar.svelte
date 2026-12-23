<script lang="ts">
  // Barra superior de 56 px (U2): franja de identidad (único uso del rojo institucional), incidente y
  // tiempo transcurrido, aviso de modo sombra (siempre visible, A2), contadores (D66), enlace
  // gateway–servidor (SIS-INT-03) o, si cae el SSE, el aviso aparte de SIS-INT-04 (A24), chip
  // "Activar sonido" (A20, D45), selector de paneles Mapa | Cuadrillas | RF y controles de
  // multipantalla (D89), Cerrar incidente (D49, A27), modo claro u oscuro y perfil.
  import { desbloquear, sonido } from '../audio.svelte';
  import { duracion, etiquetaPerfil, fechaHoraLocal } from '../formato';
  import { plataforma } from '../plataforma';
  import { abrirModal } from '../stores/modal.svelte';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { alternarListaManual, cambiarTema, fijarRolPantalla, sesion } from '../stores/sesion.svelte';
  import { contadores, incidente, nodos, salud } from '../vista';
  import AvisoModoSombra from './AvisoModoSombra.svelte';

  interface Props {
    oncambiarperfil: () => void;
    vista?: 'operativa' | 'cuadrillas' | 'rf';
    mostrarListaActual?: boolean;
  }
  let { oncambiarperfil, vista = 'operativa', mostrarListaActual = true }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const cuenta = $derived(contadores(servidor.entidades));
  const pendientesNoId = $derived(nodos(servidor.entidades, 'no_identificado').filter((n) => !n.ajeno).length);
  const sinServidor = $derived(servidor.conexion === 'sin_conexion');
  const haceServidor = $derived(Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000)));
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto);
  const cierreBloqueado = $derived(cuenta.mayday > 0);
  const p2Activa = $derived(servidor.pantallasSecundarias > 0);
  const relojActual = $derived(fechaHoraLocal(reloj.ahora));

  function abrirVentanaP2(): void {
    const u = new URL(window.location.href);
    u.searchParams.set('pantalla', 'secundaria');
    window.open(u.toString(), 'lora_beacon_p2');
  }
</script>

<header class="h-[56px] w-full bg-superficie border-b border-suave flex items-center justify-between gap-2 pr-2 shrink-0 select-none z-20 overflow-hidden" data-testid="barra-superior">
  <div class="flex items-center h-full gap-1.5 min-w-0 flex-1 overflow-hidden">
    <div
      class="w-2 h-full shrink-0 bg-institucional"
      style={servidor.cuerpo?.color_institucional ? `background-color: ${servidor.cuerpo.color_institucional}` : ''}
      title={servidor.cuerpo ? `${servidor.cuerpo.nombre} (${servidor.cuerpo.sigla})` : 'Identidad institucional'}
      data-testid="franja-institucional"
    ></div>
    <button
      type="button"
      class="hidden md:inline-flex items-center h-7 px-2 rounded-md text-xs font-bold border border-suave bg-superficie-alt text-primario hover:border-accion cursor-pointer whitespace-nowrap shrink-0"
      title={servidor.cuerpo ? `${servidor.cuerpo.nombre} — Configurar Cuerpo / Importar Excel` : 'Configurar Cuerpo de Bomberos (.xlsx)'}
      onclick={() => abrirModal({ tipo: 'configurar_cuerpo' })}
      data-testid="boton-cuerpo"
    >
      {servidor.cuerpo ? servidor.cuerpo.sigla : 'Configurar Cuerpo'}
    </button>
    <div class="flex items-center gap-1.5 min-w-0 flex-1 overflow-hidden">
      <span class="font-bold text-[14px] lg:text-[15px] tracking-tight truncate text-primario min-w-0 flex-1" data-testid="nombre-incidente">{inc?.nombre ?? 'Sin incidente abierto'}</span>
      {#if inc?.modo_sombra}<AvisoModoSombra />{/if}
      {#if servidor.datosSimulados && !servidor.demo}
        <span
          class="chip-barra shrink-0 font-bold tracking-wide bg-alerta-fondo border-alerta text-alerta-texto"
          data-testid="datos-simulados-barra"
        >
          DATOS SIMULADOS
        </span>
      {/if}
    </div>
  </div>

  <!-- Centro: Fecha/hora actual unificada con duración del incidente (visible desde 1280 px sin colisionar) -->
  <div class="hidden xl:flex items-center justify-center shrink-0">
    <div
      class="chip-barra bg-superficie-alt border-suave text-secundario"
      title="Fecha y hora actual · Tiempo transcurrido del incidente"
      data-testid="reloj-incidente"
    >
      <span class="inline-flex items-center gap-1" data-testid="reloj-actual">
        <span class="hidden 2xl:inline">{relojActual.fecha}</span>
        <strong class="text-primario font-bold">{relojActual.hora}</strong>
      </span>
      {#if inc}
        <span class="text-suave" aria-hidden="true">|</span>
        <span class="inline-flex items-center gap-1 text-primario font-bold" data-testid="duracion-incidente" title="Duración del incidente">
          <span class="text-secundario font-semibold hidden 2xl:inline">Inc.</span>
          {duracion(segundosDesde(inc.inicio))}
        </span>
      {/if}
    </div>
  </div>

  <div class="flex items-center justify-end gap-1 shrink-0">
    <!-- D119: contadores desde 800 px (tablet vertical); bajo 1280 px, compactos (ícono y número). Bajo 800 px no caben sin recortar el aviso de modo sombra. -->
    <div class="hidden min-[800px]:flex items-center gap-1 shrink-0" data-testid="contadores">
      <span
        class="chip-barra bg-ok-fondo text-ok-texto border-ok/35"
        data-testid="contador-ok"
        title="Beacons RF en estado OK"
        aria-label="{cuenta.ok} OK"
      >
        <span class="xl:hidden w-2 h-2 rounded-full bg-ok" aria-hidden="true"></span>{cuenta.ok}<span class="hidden xl:inline">&nbsp;OK</span>
      </span>
      <span
        class="chip-barra bg-superficie-alt text-primario border-suave"
        data-testid="contador-alerta"
        title="Beacons RF en alerta"
        aria-label="{cuenta.alerta} en alerta"
      >
        <svg class="xl:hidden w-2.5 h-2.5 shrink-0" viewBox="0 0 10 10" aria-hidden="true"><path d="M5 1 L9.5 9 H0.5 Z" fill="currentColor" /></svg>{cuenta.alerta}<span class="hidden xl:inline">&nbsp;en alerta</span>
      </span>
      {#if cuenta.mayday > 0}
        <span
          class="chip-barra font-bold bg-mayday text-sobre-mayday border-mayday"
          data-testid="contador-mayday"
          title="Maydays abiertos"
          aria-label="{cuenta.mayday} mayday"
        >
          <svg class="xl:hidden w-3 h-3 shrink-0" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="5.5" fill="currentColor" opacity="0.35" /><path d="M6 2.5 V7 M6 8.6 V9.6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" /></svg>{cuenta.mayday}<span class="hidden xl:inline">&nbsp;mayday</span>
        </span>
      {/if}
      {#if cuenta.sinEquipo > 0}
        <span
          class="chip-barra bg-superficie-alt text-secundario border-dashed border-fuerte/60"
          data-testid="contador-sin-equipo"
          title="Personal contabilizado sin wearable RF (dotación total: {cuenta.dotacionTotal})"
          aria-label="{cuenta.sinEquipo} sin equipo, total {cuenta.dotacionTotal}"
        >
          +{cuenta.sinEquipo}<span class="hidden xl:inline">&nbsp;sin equipo · Total {cuenta.dotacionTotal}</span>
        </span>
      {/if}
    </div>

    {#if sinServidor}
      <div
        class="chip-barra font-bold bg-alerta text-sobre-alerta border-alerta-texto"
        role="alert"
        data-testid="aviso-sin-servidor"
      >
        <svg class="w-3 h-3 shrink-0" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2 L14 14 M14 2 L2 14" stroke="currentColor" stroke-width="2.5" /></svg>
        Sin conexión con el servidor · hace {haceServidor} s
      </div>
    {:else if enlace?.conectado}
      <div class="hidden sm:inline-flex chip-barra bg-ok-fondo text-ok-texto border-ok/35" data-testid="enlace-gateway" title="Gateway conectado por USB">
        <span class="w-2 h-2 rounded-full bg-ok"></span>
        <span class="hidden 2xl:inline">Gateway conectado</span>
        <span class="2xl:hidden">GW OK</span>
      </div>
    {:else if enlace}
      <div
        class="hidden sm:inline-flex chip-barra font-bold bg-alerta text-sobre-alerta border-alerta-texto"
        role="alert"
        data-testid="enlace-gateway"
      >
        <span aria-hidden="true">▲</span>
        Sin enlace con el gateway{#if enlace.desde}&nbsp;· hace {segundosDesde(enlace.desde)} s{/if}
      </div>
    {/if}

    {#if pedirSonido}
      <button
        type="button"
        class="h-8 px-2 md:px-2.5 rounded-lg text-xs font-bold border border-alerta bg-alerta-fondo text-alerta-texto cursor-pointer whitespace-nowrap shrink-0"
        onclick={desbloquear}
        data-testid="activar-sonido"
      >
        🔇<span class="hidden md:inline"> Activar sonido</span>
      </button>
    {/if}

    {#if inc}
      {#if sesion.rolPantalla === 'secundaria'}
        <span class="chip-barra font-bold bg-superficie-alt text-accion border-accion" data-testid="badge-pantalla-2">
          Pantalla 2
        </span>
        <button
          type="button"
          class="h-8 px-2.5 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
          onclick={() => fijarRolPantalla('principal')}
          data-testid="volver-pantalla-1"
        >
          ← Pantalla 1
        </button>
      {:else if p2Activa}
        <span class="chip-barra font-bold bg-ok-fondo text-ok-texto border-ok/35" data-testid="badge-p2-activa">
          P2 activa
        </span>
        <button
          type="button"
          class="h-8 px-2.5 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-accion cursor-pointer whitespace-nowrap"
          onclick={() => alternarListaManual(mostrarListaActual)}
          data-testid="toggle-lista-manual"
        >
          {mostrarListaActual ? 'Ocultar lista' : sesion.listaManual === null ? 'Mostrar lista (auto)' : 'Mostrar lista'}
        </button>
      {:else}
        <div class="flex items-center gap-0.5 p-0.5 rounded-lg border border-suave bg-superficie-alt" role="navigation" aria-label="Paneles principales" data-testid="selector-paneles">
          <button
            type="button"
            class="h-7 px-1.5 sm:px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap {vista === 'operativa'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'operativa')}
            data-testid="nav-mapa"
          >
            Mapa
          </button>
          <button
            type="button"
            class="h-7 px-1.5 sm:px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap inline-flex items-center gap-1 {vista === 'cuadrillas'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'cuadrillas')}
            data-testid="nav-cuadrillas"
          >
            <span>Personal</span>
            {#if pendientesNoId > 0}
              <span
                class="px-1.5 py-0.2 rounded-full text-[10px] font-bold leading-tight bg-alerta text-sobre-alerta"
                title="{pendientesNoId} nodo(s) no identificado(s) por resolver"
                data-testid="badge-nav-no-identificados"
              >
                {pendientesNoId}
              </span>
            {/if}
          </button>
          <button
            type="button"
            class="h-7 px-1.5 sm:px-2 rounded-md text-xs font-semibold cursor-pointer whitespace-nowrap {vista === 'rf'
              ? 'bg-accion text-sobre-accion'
              : 'text-primario hover:bg-superficie'}"
            onclick={() => (sesion.pantalla = 'rf')}
            aria-label="Vista Técnica RF"
            data-testid="nav-rf"
          >
            RF
          </button>
        </div>

        <div class="hidden md:flex items-center gap-1">
          <button
            type="button"
            class="h-8 px-2 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
            onclick={() => fijarRolPantalla('secundaria')}
            title="Cambiar este equipo a Pantalla 2 (Personal y RF)"
            data-testid="pasar-pantalla-2"
          >
            P2
          </button>
          {#if plataforma.nombre === 'navegador'}
            <button
              type="button"
              class="h-8 px-2 rounded-lg text-xs font-semibold border border-suave bg-superficie-alt text-primario hover:border-fuerte cursor-pointer whitespace-nowrap"
              onclick={abrirVentanaP2}
              title="Abrir Pantalla 2 en otra ventana (Split Laptop)"
              aria-label="Abrir Pantalla 2 en otra ventana"
              data-testid="abrir-ventana-p2"
            >
              ↗
            </button>
          {/if}
        </div>
      {/if}

      <button
        type="button"
        class="hidden sm:inline-flex items-center justify-center h-8 px-2 rounded-lg text-xs font-semibold border border-suave bg-superficie text-primario hover:bg-superficie-alt cursor-pointer whitespace-nowrap disabled:opacity-45 disabled:cursor-not-allowed"
        disabled={cierreBloqueado}
        title={cierreBloqueado ? 'No se puede cerrar con maydays sin cerrar' : 'Cerrar incidente y exportar SCI 211 / 204'}
        aria-label="Cerrar incidente"
        onclick={() => abrirModal({ tipo: 'cerrar_incidente' })}
        data-testid="cerrar-incidente"
      >
        <span class="hidden 2xl:inline">Cerrar incidente</span><span class="2xl:hidden">Cerrar</span>
      </button>
    {/if}

    <button
      type="button"
      title="Alternar modo claro/oscuro de alto contraste"
      class="hidden sm:flex h-8 w-8 rounded-lg border border-suave bg-superficie-alt text-primario items-center justify-center cursor-pointer shrink-0"
      onclick={cambiarTema}
      data-testid="cambiar-tema"
    >
      {sesion.tema === 'light' ? '☾' : '☀'}
    </button>

    <button
      type="button"
      title="Cambiar perfil operativo"
      aria-label="Perfil: {etiquetaPerfil(sesion.perfil)}"
      class="hidden sm:inline-flex items-center gap-1 h-8 px-1.5 rounded-lg text-xs font-semibold text-secundario hover:text-primario cursor-pointer whitespace-nowrap shrink-0"
      onclick={oncambiarperfil}
    >
      <span class="hidden 2xl:inline">Perfil:</span> <strong class="text-primario">{etiquetaPerfil(sesion.perfil)}</strong>
    </button>
  </div>
</header>
