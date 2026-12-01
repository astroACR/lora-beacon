<script lang="ts">
  // Mensajes flotantes no invasivos (en lugar de alert(), como la maqueta).
  import { toasts, type Tono } from '../stores/toasts.svelte';

  const CLASE: Record<Tono, string> = {
    info: 'bg-superficie border-fuerte text-primario',
    ok: 'bg-ok-fondo border-ok text-primario',
    warn: 'bg-alerta-fondo border-alerta text-alerta-texto',
    danger: 'bg-mayday-fondo border-mayday text-mayday-texto',
  };
</script>

<div class="fixed bottom-4 left-4 z-50 flex flex-col gap-2 pointer-events-none" aria-live="polite">
  {#each toasts as t (t.id)}
    <div class="px-4 py-3 rounded-lg border-2 shadow-lg text-sm font-semibold max-w-md {CLASE[t.tono]}" role="status" data-testid="toast">
      {t.texto}
    </div>
  {/each}
</div>
