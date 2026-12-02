<script lang="ts">
  // Marco de los modales de la maqueta: fondo oscurecido, panel con borde fuerte y radio de 16 px,
  // título y ✕. Escape cierra. No se cierra al tocar el fondo (como en la maqueta): con guantes, un
  // toque fuera del panel no debe perder lo escrito.
  import type { Snippet } from 'svelte';

  interface Props {
    titulo: string;
    oncerrar: () => void;
    testid: string;
    ancho?: 'md' | 'lg' | 'xl';
    children: Snippet;
    pie?: Snippet;
  }
  let { titulo, oncerrar, testid, ancho = 'lg', children, pie }: Props = $props();

  const ANCHO = { md: 'max-w-md', lg: 'max-w-lg', xl: 'max-w-xl' };
  const id = `modal-${Math.random().toString(36).slice(2)}`;

  function tecla(e: KeyboardEvent): void {
    if (e.key === 'Escape') oncerrar();
  }
</script>

<svelte:window onkeydown={tecla} />

<div class="fixed inset-0 z-50 bg-gris-950/60 flex items-center justify-center p-4">
  <div
    class="bg-superficie border-2 border-fuerte rounded-2xl w-full p-6 shadow-2xl max-h-[90vh] flex flex-col {ANCHO[ancho]}"
    role="dialog"
    aria-modal="true"
    aria-labelledby={id}
    data-testid={testid}
  >
    <div class="flex items-center justify-between gap-3 mb-3 shrink-0">
      <h2 class="text-xl font-bold text-primario" {id}>{titulo}</h2>
      <button type="button" class="text-secundario hover:text-primario font-bold text-lg cursor-pointer w-11 h-11 -mr-2" onclick={oncerrar} aria-label="Cerrar">
        ✕
      </button>
    </div>
    <div class="overflow-y-auto flex-1 min-h-0 pr-1">
      {@render children()}
    </div>
    {#if pie}
      <div class="flex flex-wrap items-center justify-end gap-3 pt-4 mt-4 border-t border-suave shrink-0">
        {@render pie()}
      </div>
    {/if}
  </div>
</div>
