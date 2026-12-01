// Capa de lo nativo (D40). La misma compilación corre en el navegador de la laptop y en la app de
// la tablet (Capacitor, P5b). Aquí va lo que cambia entre ambos; en el navegador se degrada sin
// errores. La app reemplaza esta capa en P5b (mDNS, QR, pantalla encendida, audio sin gesto).

export interface Plataforma {
  nombre: 'navegador' | 'app';
  // A20 / D45: la app habilita el audio sin un toque previo; el navegador no (chip "Activar sonido").
  audioSinGesto: boolean;
  // URL base del servidor. En la laptop, el mismo origen que sirvió la página (FastAPI sirve web/dist).
  // En la app, la que se descubra por mDNS o QR (P5b).
  urlServidor(): string;
}

export const plataforma: Plataforma = {
  nombre: 'navegador',
  audioSinGesto: false,
  urlServidor: () => '',
};
