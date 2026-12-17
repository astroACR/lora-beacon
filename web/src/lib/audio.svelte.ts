// Motor de audio (Web Audio), portado de la maqueta: patrones distintos para el mayday y para la
// cancelación del bombero, y un tono corto al desbloquear (SW-UI-09).
//
// Los navegadores no dejan sonar audio sin una interacción previa. En la laptop se desbloquea al
// elegir el perfil; tras recargar, con el chip "Activar sonido" o con el primer toque (A20, D45).
// En la app de la tablet lo resuelve un ajuste nativo (plataforma.audioSinGesto, P5b).

// Patrones de la maqueta. Son de diseño de la interfaz, no parámetros de la tabla 4.1.
const INTERVALO_BEEP_MS = 3200; // beep no invasivo mientras haya un mayday activo sin reconocer

export const sonido = $state({ desbloqueado: false });

let ctx: AudioContext | null = null;
let bucle: ReturnType<typeof setInterval> | null = null;

function tono(tipo: OscillatorType, pasos: [number, number][], ganancia: number, duracion: number, rampa = false): void {
  if (!ctx) return;
  const t = ctx.currentTime;
  const osc = ctx.createOscillator();
  const g = ctx.createGain();
  osc.type = tipo;
  const [primero, ...resto] = pasos;
  osc.frequency.setValueAtTime(primero[0], t + primero[1]);
  for (const [f, dt] of resto) {
    if (rampa) osc.frequency.linearRampToValueAtTime(f, t + dt);
    else osc.frequency.setValueAtTime(f, t + dt);
  }
  g.gain.setValueAtTime(ganancia, t);
  g.gain.exponentialRampToValueAtTime(0.0001, t + duracion);
  osc.connect(g);
  g.connect(ctx.destination);
  osc.start(t);
  osc.stop(t + duracion + 0.02);
}

export function desbloquear(): void {
  if (sonido.desbloqueado) return;
  try {
    ctx ??= new AudioContext();
    if (ctx.state === 'suspended') {
      void ctx
        .resume()
        .then(() => {
          if (!ctx || ctx.state !== 'running') return;
          sonido.desbloqueado = true;
          tono('sine', [[660, 0]], 0.03, 0.08);
        })
        .catch(() => {
          // Navegador bloqueó audio sin gesto válido; el chip "Activar sonido" sigue visible.
        });
      return;
    }
    sonido.desbloqueado = true;
    tono('sine', [[660, 0]], 0.03, 0.08); // confirmación sutil
  } catch (e) {
    console.warn('AudioContext no disponible:', e);
  }
}

export function beepMayday(): void {
  // 880 Hz y luego 980 Hz: patrón del mayday activo.
  tono('sine', [[880, 0], [980, 0.14]], 0.09, 0.32);
}

export function beepCancelacion(): void {
  // 620 → 440 Hz descendente: patrón de la cancelación del bombero.
  tono('triangle', [[620, 0], [440, 0.25]], 0.07, 0.28, true);
}

export function iniciarBucle(): void {
  detenerBucle();
  beepMayday();
  bucle = setInterval(beepMayday, INTERVALO_BEEP_MS);
}

export function detenerBucle(): void {
  if (bucle) clearInterval(bucle);
  bucle = null;
}

export function enBucle(): boolean {
  return bucle !== null;
}
