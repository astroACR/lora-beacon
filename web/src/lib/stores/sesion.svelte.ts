// Sesión local de la interfaz: perfil, tema y pantalla.
//
// * Perfil sin contraseña (SW-UI-02, D14). Se guarda en sessionStorage (A20, D45): al recargar con
//   un incidente abierto, la interfaz vuelve directo a la vista operativa (SW-UI-08).
// * La pantalla la decide el servidor (A4): con un incidente abierto, la operativa; sin él, el
//   enlace previo (SW-UI-07).

import type { Perfil } from '../api/tipos';

export type Tema = 'light' | 'dark';
export type Pantalla = 'perfil' | 'enlace' | 'operativa';

const CLAVE_PERFIL = 'lb.perfil';
const CLAVE_TEMA = 'lb.tema';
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

function leerTema(): Tema {
  try {
    return localStorage.getItem(CLAVE_TEMA) === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

const perfilGuardado = leerPerfil();

export const sesion = $state({
  perfil: perfilGuardado,
  tema: leerTema(),
  // Con un perfil guardado (recarga), se intenta la operativa; el servidor decide si corresponde.
  pantalla: (perfilGuardado ? 'operativa' : 'perfil') as Pantalla,
  // true si esta sesión se abrió al recargar con un perfil guardado (D45: chip "Activar sonido").
  recargada: perfilGuardado !== null,
});

export function elegirPerfil(perfil: Perfil, hayIncidente: boolean): void {
  sesion.perfil = perfil;
  sesion.pantalla = hayIncidente ? 'operativa' : 'enlace';
  try {
    sessionStorage.setItem(CLAVE_PERFIL, perfil);
  } catch {
    // Sin sessionStorage (modo privado estricto): el perfil vale hasta recargar.
  }
}

export function cambiarTema(): void {
  sesion.tema = sesion.tema === 'light' ? 'dark' : 'light';
  try {
    localStorage.setItem(CLAVE_TEMA, sesion.tema);
  } catch {
    // Preferencia visual: si no se puede guardar, solo vale en esta sesión.
  }
}
