<script lang="ts">
  // Banners de mayday apilados (D44), en el orden de D65. Se usan en la vista operativa y, por D48
  // (A26), también en las pantallas de perfil y de enlace previo: un mayday sin incidente se ve igual.
  import { servidor } from '../stores/servidor.svelte';
  import { alarmasOrdenadas } from '../vista';
  import MaydayBanner from './MaydayBanner.svelte';

  const alarmas = $derived(alarmasOrdenadas(servidor.entidades));
</script>

{#each alarmas as a (a.id)}
  <MaydayBanner alarma={a} />
{/each}
