import type { CapacitorConfig } from '@capacitor/cli';

// Configuración de la app Android de la tablet (D40).
// Sirve web/dist desde http://localhost en el WebView y permite HTTP hacia la red WiFi local
// del Puesto de Mando sin certificados ni internet.
const config: CapacitorConfig = {
  appId: 'cl.lorabeacon.tablet',
  appName: 'LoRa Beacon CI',
  webDir: 'dist',
  server: {
    androidScheme: 'http',
    cleartext: true,
  },
};

export default config;
