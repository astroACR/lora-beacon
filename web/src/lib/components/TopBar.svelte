<script lang="ts">
  // Barra superior de 56 px (U2): franja de identidad (único uso del rojo institucional), incidente y
  // tiempo transcurrido, aviso de modo sombra (siempre visible, A2), contadores (D66), enlace
  // gateway–servidor (SIS-INT-03) o, si cae el SSE, el aviso aparte de SIS-INT-04 (A24), chip
  // "Activar sonido" (A20, D45), modo claro u oscuro y perfil.
  // La vista técnica RF y "Cerrar incidente" llegan en P7.
  import { desbloquear, sonido } from '../audio.svelte';
  import { duracion, etiquetaPerfil } from '../formato';
  import { plataforma } from '../plataforma';
  import { reloj, segundosDesde, servidor } from '../stores/servidor.svelte';
  import { cambiarTema, sesion } from '../stores/sesion.svelte';
  import { contadores, incidente, salud } from '../vista';
  import AvisoModoSombra from './AvisoModoSombra.svelte';

  interface Props {
    oncambiarperfil: () => void;
  }
  let { oncambiarperfil }: Props = $props();

  const inc = $derived(incidente(servidor.entidades));
  const enlace = $derived(salud(servidor.entidades));
  const cuenta = $derived(contadores(servidor.entidades));
  const sinServidor = $derived(servidor.conexion === 'sin_conexion');
  const haceServidor = $derived(Math.max(0, Math.floor((reloj.ahora - servidor.ultimoMensaje) / 1000)));
  const pedirSonido = $derived(!sonido.desbloqueado && !plataforma.audioSinGesto);
</script>

<header class="h-[56px] w-full bg-superficie border-b border-suave flex items-center justify-between gap-2 pr-3 shrink-0 select-none z-20" data-testid="barra-superior">
  <div class="flex items-center h-full gap-3 min-w-0">
    <div class="w-2 h-full shrink-0 bg-institucional" title="Identidad institucional" data-testid="franja-institucional"></div>
    <div class="flex items-center gap-2.5 min-w-0">
      <span class="font-bold text-[16px] lg:text-[18px] tracking-tight truncate text-primario min-w-0" data-testid="nombre-incidente">{inc?.nombre ?? 'Sin incidente abierto'}</span>
      {#if inc}
        <span class="text-sm font-medium text-secundario shrink-0 tabular-nums" title="Tiempo desde la apertura">{duracion(segundosDesde(inc.inicio))}</span>
        {#if inc.modo_sombra}<AvisoModoSombra />{/if}
      {/if}
    </div>
  </div>

  <div class="flex items-center gap-2 shrink-0">
    <div class="hidden md:flex items-center gap-1.5 mr-1" data-testid="contadores">
      <span class="px-2.5 py-1 rounded text-xs font-semibold bg-ok-fondo text-ok-texto" data-testid="contador-ok">{cuenta.ok} OK</span>
      <span class="px-2.5 py-1 rounded text-xs font-semibold bg-superficie-alt text-primario border border-suave" data-testid="contador-alerta">
        {cuenta.alerta} en alerta
      </span>
      {#if cuenta.mayday > 0}
        <span class="px-2.5 py-1 rounded text-xs font-bold bg-mayday text-sobre-mayday" data-testid="contador-mayday">{cuenta.mayday} mayday</span>
      {/if}
    </div>

    {#if sinServidor}
      <!-- SIS-INT-04: aviso distinto del de SIS-INT-03. Con el servidor perdido, el estado del gateway
           que quedó en pantalla ya no es confiable, así que este aviso lo reemplaza. -->
      <div
        class="px-2.5 py-1 rounded text-xs font-bold flex items-center gap-1.5 bg-alerta text-sobre-alerta border-2 border-alerta-texto"
        role="alert"
        data-testid="aviso-sin-servidor"
      >
        <svg class="w-3 h-3" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2 L14 14 M14 2 L2 14" stroke="currentColor" stroke-width="2.5" /></svg>
        Sin conexión con el servidor · hace {haceServidor} s
      </div>
    {:else if enlace?.conectado}
      <div class="px-2.5 py-1 rounded text-xs font-semibold flex items-center gap-1.5 bg-ok-fondo text-ok-texto" data-testid="enlace-gateway">
        <span class="w-2 h-2 rounded-full bg-ok"></span>
        <span class="hidden xl:inline">Gateway conectado</span>
        <span class="xl:hidden">GW OK</span>
      </div>
    {:else if enlace}
      <!-- SIS-INT-03. Fijo y sólido (en P5 se quitó el desvanecimiento de la maqueta: en la prueba del
           autor el aviso pálido no se notaba). Forma ▲ distinta de la ✕ de SIS-INT-04. -->
      <div
        class="px-2.5 py-1 rounded text-xs font-bold flex items-center gap-1.5 bg-alerta text-sobre-alerta border-2 border-alerta-texto"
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
        class="h-9 px-3 rounded-lg text-xs font-bold border-2 border-alerta bg-alerta-fondo text-alerta-texto cursor-pointer"
        onclick={desbloquear}
        data-testid="activar-sonido"
      >
        🔇 Activar sonido
      </button>
    {/if}

    <button
      type="button"
      title="Alternar modo claro/oscuro de alto contraste"
      class="h-9 w-9 rounded-lg border border-suave bg-superficie-alt text-primario flex items-center justify-center cursor-pointer"
      onclick={cambiarTema}
      data-testid="cambiar-tema"
    >
      {sesion.tema === 'light' ? '☾' : '☀'}
    </button>

    <button
      type="button"
      title="Cambiar perfil operativo"
      class="h-9 px-2.5 rounded-lg text-xs font-semibold text-secundario hover:text-primario cursor-pointer whitespace-nowrap"
      onclick={oncambiarperfil}
    >
      Perfil: <strong class="text-primario">{etiquetaPerfil(sesion.perfil)}</strong>
    </button>
  </div>
</header>
