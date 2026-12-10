<script lang="ts">
  // Divisor táctil nativo en Svelte 5 (D96 Fase 1B): usa PointerEvents con setPointerCapture,
  // umbral mínimo de arrastre (6 px) para evitar movimientos accidentales con guantes y handle
  // central amplio (≥ 44 px de área táctil). Doble clic/tap o tecla Home restaura al preset base.
  interface Props {
    orientacion: 'horizontal' | 'vertical';
    etiqueta?: string;
    valorActual?: number;
    min?: number;
    max?: number;
    onmover: (deltaPx: number) => void;
    onarrastre?: (activo: boolean) => void;
    onreset?: () => void;
  }
  let {
    orientacion,
    etiqueta,
    valorActual = 50,
    min = 0,
    max = 100,
    onmover,
    onarrastre,
    onreset,
  }: Props = $props();

  const UMBRAL_PX = 6;
  let activo = $state(false);
  let pointerId = $state<number | null>(null);
  let posInicial = 0;
  let posAnterior = 0;
  let superoUmbral = false;

  function coord(e: PointerEvent): number {
    return orientacion === 'horizontal' ? e.clientX : e.clientY;
  }

  function onpointerdown(e: PointerEvent): void {
    if (e.button !== 0 && e.pointerType === 'mouse') return;
    const el = e.currentTarget as HTMLElement;
    el.setPointerCapture?.(e.pointerId);
    pointerId = e.pointerId;
    posInicial = coord(e);
    posAnterior = posInicial;
    superoUmbral = false;
    activo = true;
    onarrastre?.(true);
  }

  function onpointermove(e: PointerEvent): void {
    if (!activo || e.pointerId !== pointerId) return;
    const actual = coord(e);
    if (!superoUmbral) {
      if (Math.abs(actual - posInicial) < UMBRAL_PX) return;
      superoUmbral = true;
      posAnterior = actual;
      return;
    }
    const delta = actual - posAnterior;
    if (delta !== 0) {
      posAnterior = actual;
      onmover(delta);
    }
  }

  function terminar(e: PointerEvent): void {
    if (!activo || e.pointerId !== pointerId) return;
    const el = e.currentTarget as HTMLElement;
    if (el.hasPointerCapture?.(e.pointerId)) {
      el.releasePointerCapture(e.pointerId);
    }
    activo = false;
    pointerId = null;
    superoUmbral = false;
    onarrastre?.(false);
  }

  function onkeydown(e: KeyboardEvent): void {
    if (orientacion === 'horizontal') {
      if (e.key === 'ArrowLeft') {
        e.preventDefault();
        onmover(-24);
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        onmover(24);
      }
    } else {
      if (e.key === 'ArrowUp') {
        e.preventDefault();
        onmover(-24);
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        onmover(24);
      }
    }
    if (e.key === 'Home' || e.key === 'Enter') {
      e.preventDefault();
      onreset?.();
    }
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div
  role="separator"
  tabindex="0"
  aria-orientation={orientacion}
  aria-label={etiqueta ??
    (orientacion === 'horizontal'
      ? 'Ajustar ancho entre mapa y lista de personal'
      : 'Ajustar alto entre mapa y lista de personal')}
  aria-valuenow={Math.round(valorActual)}
  aria-valuemin={min}
  aria-valuemax={max}
  data-testid="divisor-paneles"
  data-orientacion={orientacion}
  class="relative shrink-0 select-none touch-none flex items-center justify-center bg-suave/50 hover:bg-accion/30 focus-visible:outline-2 focus-visible:outline-accion transition-colors {orientacion ===
  'horizontal'
    ? 'w-2.5 cursor-col-resize'
    : 'h-2.5 w-full cursor-row-resize'} {activo ? 'bg-accion/45' : ''}"
  {onpointerdown}
  {onpointermove}
  onpointerup={terminar}
  onpointercancel={terminar}
  ondblclick={() => onreset?.()}
  {onkeydown}
  title="Arrastra para redimensionar · Doble toque para restaurar"
>
  <span
    class="pointer-events-none flex items-center justify-center rounded-full border border-fuerte bg-superficie shadow-xs {orientacion ===
    'horizontal'
      ? 'w-3.5 h-11 flex-col gap-1'
      : 'h-3.5 w-11 flex-row gap-1'}"
  >
    <span class="w-1 h-1 rounded-full bg-secundario"></span>
    <span class="w-1 h-1 rounded-full bg-secundario"></span>
    <span class="w-1 h-1 rounded-full bg-secundario"></span>
  </span>
</div>
