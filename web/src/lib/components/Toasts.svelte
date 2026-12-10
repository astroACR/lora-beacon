<script lang="ts">
  // Mensajes flotantes no invasivos (en lugar de alert(), como la maqueta).
  import { toasts, type Tono } from '../stores/toasts.svelte';

  interface Props {
    embebido?: boolean;
  }
  let { embebido = false }: Props = $props();

  const CLASE: Record<Tono, string> = {
    info: 'bg-superficie border-suave text-primario',
    ok: 'bg-ok-fondo border-ok text-primario',
    warn: 'bg-alerta-fondo border-alerta text-alerta-texto',
    danger: 'bg-mayday-fondo border-mayday text-mayday-texto',
  };
</script>

{#if toasts.length > 0}
  <div
    class="{embebido
      ? 'flex flex-col gap-1.5 pointer-events-none w-full'
      : 'fixed bottom-4 left-4 z-50 flex flex-col gap-2 pointer-events-none'}"
    aria-live="polite"
  >
    {#each toasts as t (t.id)}
      <div
        class="{embebido ? 'px-3 py-2 text-xs' : 'px-4 py-3 text-sm max-w-md'} rounded-lg border shadow-lg font-semibold {CLASE[t.tono]}"
        role="status"
        data-testid="toast"
      >
        {t.texto}
      </div>
    {/each}
  </div>
{/if}
