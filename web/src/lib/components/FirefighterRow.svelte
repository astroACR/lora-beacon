<script lang="ts">
  // Fila compacta (handoff-ui.md): estado, identificación, alertas bajo el nombre y tiempos.
  import type { Bombero } from '../api/tipos';
  import { duracion, edad } from '../formato';
  import { segundosDesde, servidor } from '../stores/servidor.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    bombero: Bombero;
    enfocado?: boolean;
    onenfocar?: () => void;
    mostrarCompania?: boolean;
  }
  let { bombero: b, enfocado = false, onenfocar, mostrarCompania = false }: Props = $props();

  const enMayday = $derived(b.estado === 'mayday' || b.estado === 'cancelado_bombero');
  const contacto = $derived(segundosDesde(b.ultimo_contacto));
  const desplegado = $derived(segundosDesde(b.desplegado_desde));
  const abrevEsp = $derived(new Map(servidor.especialidades.map((e) => [e.nombre, e.abreviatura])));
  const espBadges = $derived(
    (b.especialidades ?? []).slice(0, 2).map((nombre) => ({ nombre, abrev: abrevEsp.get(nombre) ?? nombre })),
  );
  const hayAlertas = $derived(b.estado !== 'ok' || b.insignias.length > 0 || b.alerta_t_zona);
</script>

<button
  type="button"
  class="fila-bombero w-full min-h-[30px] px-3 py-1 flex items-center justify-between gap-2 border-b border-suave/40 text-left cursor-pointer select-none {enMayday
    ? 'bg-mayday-fondo'
    : ''} {enfocado ? 'ring-2 ring-inset ring-accion' : ''}"
  onclick={onenfocar}
  data-testid="fila-bombero"
  data-estado={b.estado}
  data-caracterizado={b.caracterizado}
  aria-label="{b.caracterizado ? b.nombre : `Nodo ${b.dispositivo_id} sin caracterizar`}, {b.estado}"
>
  <span class="flex min-w-0 flex-1 items-start gap-1.5">
    <span class="flex shrink-0 items-center gap-1.5 pt-0.5">
      <StatusIcon estado={b.estado} />
      {#if mostrarCompania}
        <span
          class="w-1 h-4 rounded-full shrink-0"
          style="background-color: {b.compania_color ?? 'var(--color-borde-suave)'}"
          title={b.compania_nombre ?? 'Sin compañía'}
          data-testid="barra-compania"
        ></span>
      {/if}
      {#if b.lider}<span class="text-xs font-bold text-primario shrink-0" title="Líder de cuadrilla">★</span>{/if}
      {#if b.codigo_oficial}
        <span
          class="px-1.5 py-0.2 rounded text-[11px] font-mono font-bold bg-superficie-alt border border-fuerte/50 text-primario shrink-0"
          title="{b.rango ?? 'Oficial'} ({b.compania_nombre_corto ?? ''})"
          data-testid="codigo-oficial"
        >
          {b.codigo_oficial}
        </span>
      {/if}
    </span>
    <span class="flex min-w-0 flex-1 flex-col items-start">
      <span class="flex min-w-0 max-w-full items-center gap-1.5">
        {#if b.caracterizado}
          <span class="text-[13.5px] truncate {enMayday ? 'font-bold text-mayday-texto' : 'font-medium text-primario'}">
            {b.nombre}
          </span>
          {#if b.dispositivo_id}
            <span class="text-[10.5px] font-mono text-secundario shrink-0" data-testid="baliza-id">#{b.dispositivo_id}</span>
          {/if}
        {:else}
          <span class="text-[13px] truncate italic text-secundario">
            Nodo <strong class="not-italic font-mono text-primario">{b.dispositivo_id}</strong> · Sin caracterizar
          </span>
        {/if}
        {#each espBadges as esp (esp.nombre)}
          <span
            class="hidden sm:inline-block px-1 py-0.2 rounded text-[10px] font-bold bg-superficie-alt text-secundario border border-suave/70 whitespace-nowrap shrink-0"
            title={esp.nombre}
            data-testid="badge-especialidad"
          >
            {esp.abrev}
          </span>
        {/each}
      </span>
      {#if hayAlertas}
        <span class="mt-0.5 flex max-w-full flex-wrap items-center gap-1 leading-none" data-testid="alertas-integrante">
          {#if b.estado !== 'ok'}<StatusBadge estado={b.estado} bat={b.bat_pct} temp={b.temp_c} secundaria />{/if}
          {#each b.insignias as i (i)}<StatusBadge estado={i} bat={b.bat_pct} temp={b.temp_c} secundaria />{/each}
          {#if b.alerta_t_zona}
            <span class="rounded border border-alerta bg-alerta-fondo px-1.5 text-[10px] font-semibold leading-[14px] text-alerta-texto">Rotar</span>
          {/if}
        </span>
      {/if}
    </span>
  </span>

  <span class="flex items-center gap-2 shrink-0">
    <span class="text-[12.5px] text-secundario w-10 text-right tabular-nums" title="Último contacto" data-testid="ultimo-contacto">
      {edad(contacto)}
    </span>
    <span
      class="text-[12.5px] w-[54px] flex items-center justify-end gap-0.5 tabular-nums {b.alerta_t_zona ? 'font-semibold text-alerta-texto' : 'text-secundario'}"
      title={b.alerta_t_zona ? 'Tiempo desplegado: supera T_zona' : 'Tiempo desplegado'}
      data-alerta-t-zona={b.alerta_t_zona}
    >
      {#if b.alerta_t_zona}
        <svg class="w-3 h-3 shrink-0" viewBox="0 0 16 16" aria-label="Supera T_zona">
          <circle cx="8" cy="8" r="6.5" fill="var(--color-estado-alerta-relleno)" stroke="var(--color-estado-alerta-texto)" stroke-width="1.2" />
          <path d="M8 4.5 V8 L10.5 9.5" fill="none" stroke="var(--color-estado-alerta-sobre-relleno)" stroke-width="1.5" stroke-linecap="round" />
        </svg>
      {/if}
      {duracion(desplegado)}
    </span>
  </span>
</button>
