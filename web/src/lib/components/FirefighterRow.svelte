<script lang="ts">
  // Fila de 28 px (U2): ícono por forma, ★ del líder, nombre, insignia del estado (más las
  // condiciones secundarias, D43), antigüedad del último contacto (SIS-CON-01) y tiempo desplegado
  // (SIS-CON-05). La alerta de T_zona es el tiempo en ámbar con un reloj (A9, forma + color).
  import type { Bombero } from '../api/tipos';
  import { duracion, edad } from '../formato';
  import { segundosDesde } from '../stores/servidor.svelte';
  import StatusBadge from './StatusBadge.svelte';
  import StatusIcon from './StatusIcon.svelte';

  interface Props {
    bombero: Bombero;
    enfocado?: boolean;
    onenfocar?: () => void;
  }
  let { bombero: b, enfocado = false, onenfocar }: Props = $props();

  const enMayday = $derived(b.estado === 'mayday' || b.estado === 'cancelado_bombero');
  const contacto = $derived(segundosDesde(b.ultimo_contacto));
  const desplegado = $derived(segundosDesde(b.desplegado_desde));
</script>

<button
  type="button"
  class="fila-bombero w-full h-[28px] px-3 flex items-center justify-between gap-2 border-b border-suave/40 text-left cursor-pointer select-none {enMayday
    ? 'bg-mayday-fondo'
    : ''} {enfocado ? 'ring-2 ring-inset ring-accion' : ''}"
  onclick={onenfocar}
  data-testid="fila-bombero"
  data-estado={b.estado}
  aria-label="{b.nombre}, {b.estado}"
>
  <span class="flex items-center gap-2 min-w-0">
    <StatusIcon estado={b.estado} />
    {#if b.lider}<span class="text-xs font-bold text-primario shrink-0" title="Líder de cuadrilla">★</span>{/if}
    <span class="text-[14px] truncate {enMayday ? 'font-bold text-mayday-texto' : 'font-medium text-primario'}">{b.nombre}</span>
  </span>

  <span class="flex items-center gap-2.5 shrink-0">
    <span class="flex items-center gap-1">
      <StatusBadge estado={b.estado} bat={b.bat_pct} temp={b.temp_c} />
      {#each b.insignias as i (i)}<StatusBadge estado={i} bat={b.bat_pct} temp={b.temp_c} secundaria />{/each}
    </span>
    <span class="text-[13px] text-secundario w-11 text-right tabular-nums" title="Último contacto" data-testid="ultimo-contacto">
      {edad(contacto)}
    </span>
    <span
      class="text-[13px] w-[58px] flex items-center justify-end gap-0.5 tabular-nums {b.alerta_t_zona ? 'font-semibold text-alerta-texto' : 'text-secundario'}"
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
