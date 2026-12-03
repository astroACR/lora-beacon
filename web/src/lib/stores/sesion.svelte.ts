// Sesión local de la interfaz: perfil, tema y pantalla.
//
// * Perfil sin contraseña (SW-UI-02, D14). Se guarda en sessionStorage (A20, D45): al recargar con
//   un incidente abierto, la interfaz vuelve directo a la vista operativa (SW-UI-08).
// * La pantalla la decide el servidor (A4): con un incidente abierto, la operativa; sin él, el
//   enlace previo (SW-UI-07).

import type { Perfil, RolPantalla } from '../api/tipos';

export type Tema = 'light' | 'dark';
export type Pantalla = 'perfil' | 'enlace' | 'operativa' | 'cuadrillas' | 'rf' | 'cerrado';
export type TabSecundaria = 'cuadrillas' | 'rf';

const CLAVE_PERFIL = 'lb.perfil';
const CLAVE_TEMA = 'lb.tema';
const CLAVE_CERRADO = 'lb.cerrado';
const CLAVE_ROL_PANTALLA = 'lb.rol_pantalla';
const PERFILES: Perfil[] = ['ci', 'ayudante_general', 'operador_rf'];

export const ETIQUETA_PERFIL: Record<Perfil, string> = {
  ci: 'CI',
  ayudante_general: 'Ayudante general',
  operador_rf: 'Operador de RF',
};

function leerPerfil(): Perfil | null {
  try {
    const p = sessionStorage.getItem(CLAVE_PERFIL);
    return PERFILES.includes(p as Perfil) ? (p as Perfil) : null;
  } catch {
    return null;
  }
}

function leerCerrado(): number | null {
  try {
    const v = sessionStorage.getItem(CLAVE_CERRADO);
    const n = v ? Number(v) : NaN;
    return Number.isInteger(n) && n > 0 ? n : null;
  } catch {
    return null;
  }
}

function leerTema(): Tema {
  try {
    return localStorage.getItem(CLAVE_TEMA) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

function leerRolPantalla(): RolPantalla {
  try {
    const p = new URLSearchParams(window.location.search).get('pantalla');
    if (p === 'secundaria' || p === 'principal') {
      sessionStorage.setItem(CLAVE_ROL_PANTALLA, p);
      return p;
    }
    const g = sessionStorage.getItem(CLAVE_ROL_PANTALLA);
    return g === 'secundaria' ? 'secundaria' : 'principal';
  } catch {
    return 'principal';
  }
}

const perfilGuardado = leerPerfil();
const cerradoGuardado = leerCerrado();
const rolGuardado = leerRolPantalla();

export const sesion = $state({
  perfil: perfilGuardado,
  tema: leerTema(),
  rolPantalla: rolGuardado as RolPantalla,
  secTab: (perfilGuardado === 'operador_rf' ? 'rf' : 'cuadrillas') as TabSecundaria,
  vistaDivididaSec: false,
  // Anulación manual de la lista lateral en Panel 1 (null = automático según Pantalla 2).
  listaManual: null as boolean | null,
  // Con un perfil guardado (recarga), se intenta la operativa (o cerrado si quedó abierto).
  pantalla: (perfilGuardado ? (cerradoGuardado ? 'cerrado' : 'operativa') : 'perfil') as Pantalla,
  incidenteCerradoId: cerradoGuardado,
  // true si esta sesión se abrió al recargar con un perfil guardado (D45: chip "Activar sonido").
  recargada: perfilGuardado !== null,
});

function guardarCerrado(id: number | null): void {
  sesion.incidenteCerradoId = id;
  try {
    if (id === null) sessionStorage.removeItem(CLAVE_CERRADO);
    else sessionStorage.setItem(CLAVE_CERRADO, String(id));
  } catch {
    // Sin sessionStorage: solo vale en memoria.
  }
}

export function elegirPerfil(perfil: Perfil, hayIncidente: boolean, rol?: RolPantalla): void {
  sesion.perfil = perfil;
  guardarCerrado(null);
  if (rol) fijarRolPantalla(rol);
  sesion.secTab = perfil === 'operador_rf' ? 'rf' : 'cuadrillas';
  // SW-UI-03: CI y ayudante abren en vista operativa; operador de RF en vista técnica RF.
  sesion.pantalla = hayIncidente ? (perfil === 'operador_rf' ? 'rf' : 'operativa') : 'enlace';
  try {
    sessionStorage.setItem(CLAVE_PERFIL, perfil);
  } catch {
    // Sin sessionStorage (modo privado estricto): el perfil vale hasta recargar.
  }
}

export function fijarRolPantalla(rol: RolPantalla): void {
  sesion.rolPantalla = rol;
  sesion.listaManual = null;
  if (rol === 'secundaria' && sesion.pantalla === 'rf') {
    sesion.secTab = 'rf';
  }
  try {
    sessionStorage.setItem(CLAVE_ROL_PANTALLA, rol);
  } catch {
    // Sin sessionStorage: solo vale en memoria.
  }
}

export function alternarListaManual(actualVisible: boolean): void {
  sesion.listaManual = !actualVisible;
}

export function resetearListaManual(): void {
  sesion.listaManual = null;
}

export function irACerrado(incidenteId: number): void {
  guardarCerrado(incidenteId);
  sesion.pantalla = 'cerrado';
}

export function limpiarCerrado(destino: 'perfil' | 'enlace' = 'enlace'): void {
  guardarCerrado(null);
  sesion.pantalla = destino;
}

export function cambiarTema(): void {
  sesion.tema = sesion.tema === 'light' ? 'dark' : 'light';
  try {
    localStorage.setItem(CLAVE_TEMA, sesion.tema);
  } catch {
    // Preferencia visual: si no se puede guardar, solo vale en esta sesión.
  }
}
