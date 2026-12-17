// Capa de lo nativo (D40). La misma compilación corre en el navegador de la laptop y en la app
// Android de la tablet (Capacitor, P5b). En el navegador se degrada sin errores y mantiene el
// mismo origen (`urlServidor() === ''`) para garantizar 0 peticiones externas (SIS-INT-01).
// En pruebas E2E se puede simular el modo tablet con `?cliente=tablet` en la URL.

import { Capacitor, registerPlugin } from '@capacitor/core';
import type { RespuestaVersion } from './api/tipos';

export const CLAVE_URL_SERVIDOR = 'lora_beacon.url_servidor';
export const CLAVE_TOKEN_PM = 'lora_beacon.token_pm';
export const CONTRATO_B4_ESPERADO = 1;

export interface ResultadoServidorNativo {
  url: string;
  host: string;
  puerto: number;
  nombre?: string;
}

interface LoraBeaconNativoPlugin {
  mantenerPantallaEncendida(opciones?: { activo?: boolean }): Promise<{ activo: boolean }>;
  buscarServidor(opciones?: { timeoutMs?: number }): Promise<ResultadoServidorNativo>;
}

const nativo = registerPlugin<LoraBeaconNativoPlugin>('LoraBeaconNativo');

export interface Plataforma {
  readonly nombre: 'navegador' | 'app';
  readonly nativa: boolean;
  // A20 / D45: la app habilita el audio sin toque previo; el navegador muestra el chip "Activar sonido".
  readonly audioSinGesto: boolean;
  // URL base del servidor. En la laptop, '' (mismo origen). En la app, la guardada o descubierta.
  urlServidor(): string;
  urlGuardada(): string | null;
  fijarUrlServidor(url: string | null): string | null;
  tokenPm(): string | null;
  fijarTokenPm(token: string | null): void;
  mantenerPantallaEncendida(activo?: boolean): Promise<void>;
  descubrirServidor(timeoutMs?: number): Promise<string | null>;
}

export function extraerUrlYToken(entrada: string | null | undefined): { origin: string | null; token: string | null } {
  if (!entrada) return { origin: null, token: null };
  const limpia = entrada.trim();
  if (!limpia) return { origin: null, token: null };
  const conEsquema = /^https?:\/\//i.test(limpia) ? limpia : `http://${limpia}`;
  try {
    const u = new URL(conEsquema);
    if (u.protocol !== 'http:' && u.protocol !== 'https:') return { origin: null, token: null };
    if (!u.hostname) return { origin: null, token: null };
    const token = u.searchParams.get('token_pm')?.trim() || null;
    return { origin: u.origin, token };
  } catch {
    return { origin: null, token: null };
  }
}

export function normalizarUrlServidor(entrada: string | null | undefined): string | null {
  return extraerUrlYToken(entrada).origin;
}

export async function consultarVersionServidor(baseUrl: string, timeoutMs = 4000): Promise<RespuestaVersion> {
  const ctrl = new AbortController();
  const temporizador = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const r = await fetch(`${baseUrl}/api/version`, { cache: 'no-store', signal: ctrl.signal });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const datos = (await r.json()) as Partial<RespuestaVersion>;
    if (typeof datos?.contrato_b4 !== 'number' || typeof datos?.servidor !== 'string') {
      throw new Error('Respuesta inválida de /api/version');
    }
    return {
      servicio: typeof datos.servicio === 'string' ? datos.servicio : 'lora-beacon',
      servidor: datos.servidor,
      contrato_b4: datos.contrato_b4,
      urls_lan: Array.isArray(datos.urls_lan) ? datos.urls_lan : [],
      requiere_token_pm: Boolean(datos.requiere_token_pm),
      token_pm: typeof datos.token_pm === 'string' ? datos.token_pm : undefined,
    };
  } finally {
    clearTimeout(temporizador);
  }
}

function esModoApp(): boolean {
  if (Capacitor.isNativePlatform()) return true;
  if (typeof window === 'undefined') return false;
  try {
    return new URLSearchParams(window.location.search).get('cliente') === 'tablet';
  } catch {
    return false;
  }
}

function leerUrlGuardada(): string | null {
  if (typeof localStorage === 'undefined') return null;
  try {
    return normalizarUrlServidor(localStorage.getItem(CLAVE_URL_SERVIDOR));
  } catch {
    return null;
  }
}

function guardarUrl(url: string | null): void {
  if (typeof localStorage === 'undefined') return;
  try {
    if (url === null) localStorage.removeItem(CLAVE_URL_SERVIDOR);
    else localStorage.setItem(CLAVE_URL_SERVIDOR, url);
  } catch {
    // Sin localStorage disponible: la URL queda solo en memoria durante la sesión.
  }
}

function guardarToken(token: string | null): void {
  if (typeof localStorage === 'undefined') return;
  try {
    if (token === null) localStorage.removeItem(CLAVE_TOKEN_PM);
    else localStorage.setItem(CLAVE_TOKEN_PM, token);
  } catch {
    // Sin localStorage disponible: el token queda solo en memoria durante la sesión.
  }
}

function leerTokenGuardado(): string | null {
  if (typeof window !== 'undefined') {
    try {
      const sp = new URLSearchParams(window.location.search);
      const tokUrl = sp.get('token_pm')?.trim();
      if (tokUrl) {
        guardarToken(tokUrl);
        sp.delete('token_pm');
        const q = sp.toString();
        const limpia = `${window.location.pathname}${q ? `?${q}` : ''}${window.location.hash}`;
        window.history.replaceState(null, '', limpia);
        return tokUrl;
      }
    } catch {
      // Ignorar si location o history no permiten limpieza.
    }
  }
  if (typeof localStorage === 'undefined') return null;
  try {
    return localStorage.getItem(CLAVE_TOKEN_PM)?.trim() || null;
  } catch {
    return null;
  }
}

const nativa = Capacitor.isNativePlatform();
const modoApp = esModoApp();
let urlActual: string | null = modoApp ? leerUrlGuardada() : null;
let tokenActual: string | null = leerTokenGuardado();

async function probarGuardada(url: string, timeoutMs: number): Promise<string | null> {
  try {
    await consultarVersionServidor(url, timeoutMs);
    return url;
  } catch {
    return null;
  }
}

async function buscarPorMdns(timeoutMs: number): Promise<string | null> {
  if (!nativa) return null;
  try {
    const res = await nativo.buscarServidor({ timeoutMs });
    return normalizarUrlServidor(res?.url);
  } catch {
    return null;
  }
}

export const plataforma: Plataforma = {
  nombre: modoApp ? 'app' : 'navegador',
  nativa,
  audioSinGesto: modoApp,

  urlServidor(): string {
    if (!modoApp) return '';
    return urlActual ?? '';
  },

  urlGuardada(): string | null {
    if (!modoApp) return null;
    return urlActual;
  },

  fijarUrlServidor(entrada: string | null): string | null {
    if (!modoApp) return null;
    const { origin, token } = entrada === null ? { origin: null, token: null } : extraerUrlYToken(entrada);
    if (entrada !== null && origin === null) return null;
    urlActual = origin;
    guardarUrl(origin);
    if (token) {
      tokenActual = token;
      guardarToken(token);
    }
    return origin;
  },

  tokenPm(): string | null {
    return tokenActual;
  },

  fijarTokenPm(token: string | null): void {
    const limpio = token?.trim() || null;
    tokenActual = limpio;
    guardarToken(limpio);
  },

  async mantenerPantallaEncendida(activo = true): Promise<void> {
    if (!nativa) return;
    try {
      await nativo.mantenerPantallaEncendida({ activo });
    } catch {
      // Si el dispositivo no soporta el ajuste dinámico, FLAG_KEEP_SCREEN_ON ya se fijó en MainActivity.
    }
  },

  async descubrirServidor(timeoutMs = 5000): Promise<string | null> {
    if (!modoApp) return null;
    const guardada = urlActual;

    const promesaGuardada = guardada ? probarGuardada(guardada, Math.min(timeoutMs, 2500)) : Promise.resolve(null);
    const promesaMdns = buscarPorMdns(timeoutMs);

    const validaGuardada = await promesaGuardada;
    if (validaGuardada) return validaGuardada;

    const descubierta = await promesaMdns;
    if (descubierta) {
      urlActual = descubierta;
      guardarUrl(descubierta);
      return descubierta;
    }
    return null;
  },
};
