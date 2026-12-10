// Persistencia local del layout de Panel 1 (D96 Fase 1B).
// Conserva por defecto 480 px horizontales (SIS-UI-01) y 56 % mapa en retrato vertical.

export type PresetLayout = 'default' | 'mapa' | 'personal';

const CLAVE_LAYOUT = 'lb.layout.v1';

export const HORIZONTAL_DEFECTO = 480;
export const HORIZONTAL_MIN = 340;
export const HORIZONTAL_MAX = 640;

export const VERTICAL_DEFECTO = 56;
export const VERTICAL_MIN = 32;
export const VERTICAL_MAX = 74;

export const PERSONAL_DEFECTO = 44;
export const PERSONAL_MIN = 25;
export const PERSONAL_MAX = 65;

const PRESETS: Record<PresetLayout, { h: number; v: number }> = {
  default: { h: 480, v: 56 },
  mapa: { h: 360, v: 70 },
  personal: { h: 580, v: 40 },
};

function clamp(valor: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, Math.round(valor)));
}

function leerLayout(): { horizontalPx: number; verticalPct: number; personalPct: number } {
  try {
    const raw = localStorage.getItem(CLAVE_LAYOUT);
    if (!raw) return { horizontalPx: HORIZONTAL_DEFECTO, verticalPct: VERTICAL_DEFECTO, personalPct: PERSONAL_DEFECTO };
    const parsed = JSON.parse(raw) as Partial<{ horizontalPx: number; verticalPct: number; personalPct: number }>;
    return {
      horizontalPx:
        typeof parsed.horizontalPx === 'number'
          ? clamp(parsed.horizontalPx, HORIZONTAL_MIN, HORIZONTAL_MAX)
          : HORIZONTAL_DEFECTO,
      verticalPct:
        typeof parsed.verticalPct === 'number'
          ? clamp(parsed.verticalPct, VERTICAL_MIN, VERTICAL_MAX)
          : VERTICAL_DEFECTO,
      personalPct:
        typeof parsed.personalPct === 'number'
          ? clamp(parsed.personalPct, PERSONAL_MIN, PERSONAL_MAX)
          : PERSONAL_DEFECTO,
    };
  } catch {
    return { horizontalPx: HORIZONTAL_DEFECTO, verticalPct: VERTICAL_DEFECTO, personalPct: PERSONAL_DEFECTO };
  }
}

export const layout = $state(leerLayout());

function guardar(): void {
  try {
    localStorage.setItem(
      CLAVE_LAYOUT,
      JSON.stringify({
        horizontalPx: layout.horizontalPx,
        verticalPct: layout.verticalPct,
        personalPct: layout.personalPct,
      }),
    );
  } catch {
    // Preferencia visual: si localStorage falla, solo vale en memoria.
  }
}

export function fijarHorizontalPx(px: number): void {
  layout.horizontalPx = clamp(px, HORIZONTAL_MIN, HORIZONTAL_MAX);
  guardar();
}

export function fijarVerticalPct(pct: number): void {
  layout.verticalPct = clamp(pct, VERTICAL_MIN, VERTICAL_MAX);
  guardar();
}

export function fijarPersonalPct(pct: number): void {
  layout.personalPct = clamp(pct, PERSONAL_MIN, PERSONAL_MAX);
  guardar();
}

export function resetPersonalPct(): void {
  layout.personalPct = PERSONAL_DEFECTO;
  guardar();
}

export function aplicarPreset(preset: PresetLayout, esVertical: boolean): void {
  const p = PRESETS[preset];
  if (esVertical) layout.verticalPct = p.v;
  else layout.horizontalPx = p.h;
  guardar();
}

export function presetActual(esVertical: boolean): PresetLayout | 'custom' {
  for (const k of ['default', 'mapa', 'personal'] as const) {
    const p = PRESETS[k];
    if (esVertical ? Math.abs(layout.verticalPct - p.v) <= 1 : Math.abs(layout.horizontalPx - p.h) <= 4) {
      return k;
    }
  }
  return 'custom';
}
