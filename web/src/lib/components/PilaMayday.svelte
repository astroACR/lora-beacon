<script lang="ts">
  // Banners de mayday apilados (D44), en el orden de D65. Se usan en la vista operativa y, por D48
  // (A26), también en las pantallas de perfil y de enlace previo: un mayday sin incidente se ve igual.
  import { servidor } from '../stores/servidor.svelte';
  import { alarmasOrdenadas, incidente } from '../vista';
  import MaydayBanner from './MaydayBanner.svelte';

  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
  const hayIncidente = $derived(incidente(servidor.entidades) !== null);
</script>

{#each alarmas as a (a.id)}
  <MaydayBanner alarma={a} />
{/each}
{#if hayIncidente && alarmas.length > 0}
  <div
    class="mx-2.5 mt-1.5 px-3 py-1.5 rounded-lg bg-superficie border border-fuerte text-xs font-semibold text-primario"
    data-testid="motivo-cierre-bloqueado"
  >
    Cierre del incidente deshabilitado: hay {alarmas.length === 1 ? 'un mayday sin cerrar' : `${alarmas.length} maydays sin cerrar`} (ciérralo con «Emergencia superada», D49).
  </div>
{/if}
