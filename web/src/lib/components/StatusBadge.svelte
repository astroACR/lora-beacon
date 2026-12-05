<script lang="ts">
  // Insignia de estado de la maqueta. El estado lo calcula el motor del servidor (D43); aquí solo
  // se muestra su texto. OK no lleva insignia.
  import type { EstadoBombero } from '../api/tipos';

  interface Props {
    estado: EstadoBombero | 'no_identificado';
    bat?: number | null;
    temp?: number | null;
    secundaria?: boolean; // condición secundaria (insignia extra de D43)
  }
  let { estado, bat = null, temp = null, secundaria = false }: Props = $props();

  const texto = $derived.by(() => {
    switch (estado) {
      case 'sin_reporte':
        return 'Sin reporte';
      case 'inmovil':
        return 'Inmóvil';
      case 'termica':
        return temp === null ? 'Térmica' : `Térmica ${Math.round(temp)}°C`;
      case 'bateria_baja':
        return bat === null ? 'Batería baja' : `Batería baja (${bat}%)`;
      case 'mayday':
        return 'MAYDAY';
      case 'cancelado_bombero':
        return 'Cancelado por bombero';
      case 'no_identificado':
        return 'No identificado';
      case 'sin_equipo':
        return 'Sin equipo';
      default:
        return '';
    }
  });

  const clase = $derived.by(() => {
    switch (estado) {
      case 'sin_reporte':
      case 'no_identificado':
      case 'sin_equipo':
        return 'bg-superficie-alt text-sin-reporte-texto border border-suave';
      case 'inmovil':
      case 'termica':
      case 'bateria_baja':
        return 'bg-alerta-fondo text-alerta-texto border border-alerta';
      case 'mayday':
        return 'bg-mayday text-sobre-mayday font-bold';
      case 'cancelado_bombero':
        return 'bg-superficie text-mayday-texto border-[1.5px] border-mayday';
      default:
        return '';
    }
  });
</script>

{#if texto}
  <span
    class="rounded font-semibold whitespace-nowrap {secundaria ? 'px-1.5 text-[10px] leading-[14px]' : 'px-2 py-0.5 text-[11px] leading-4'} {clase}"
    data-insignia={estado}
  >
    {texto}
  </span>
{/if}
