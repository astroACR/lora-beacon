# Resumen de investigación

Hallazgos clave de la investigación previa al plan (noviembre 2026). Sirve para pegar en una sesión nueva o en un agente de coding sin arrastrar toda la conversación.

## Conceptos corregidos

| Idea inicial | Veredicto | Corrección |
|---|---|---|
| "Comunicación LoRaWAN con Meshtastic" | Incorrecta | LoRa es la capa física; LoRaWAN es una red en estrella con gateway; Meshtastic es una malla propia sobre LoRa, sin LoRaWAN |
| "Beacons con geolocalización" | Parcial | GNSS funciona en forestal; dentro de estructuras no hay fix confiable |
| "Postear posición cada X tiempo" | Parcial | X está acotado por el tiempo en aire del canal compartido (T_mín = N·ToA·k/U) |
| "WiFi o radar para rastrear beacons cerca" | Radar: incorrecta; WiFi: parcial | El radar detecta personas, no beacons. WiFi RTT degrada a ~5 m sin línea de vista. UWB es la opción para el RIT |
| Meshtastic como sistema de seguridad de vida | Riesgosa | Broadcasts sin confirmación de extremo a extremo; debe complementar, no reemplazar |
| Electrónica comercial dentro del incendio | Incorrecta | NIST: radios fallaron a 160 °C (Clase II) en < 15 min |

## Estado del arte (resumen)

- **Contabilidad manual SCI** (pizarras): estándar, sin posición.
- **Localizadores por intensidad de señal** (Scott Pak-Tracker): dirección "frío/caliente", comercial.
- **MSA LUNAR:** LTE + red ad hoc + dirección y distancia con cámara térmica; propietario.
- **GNSS + malla + ATAK** en forestal: pilotos (Colorado con goTenna; WildfireMesh con Meshtastic).
- **UWB ad hoc** (DHS, CELIDON): distancia por tiempo de vuelo sin infraestructura; prototipos.
- **PDR inercial:** deriva; MEMS de consumo con error >> 25 % de la distancia.
- **POINTER (DHS/JPL):** campos magnetoquasiestáticos, precisión de centímetros; hardware especializado.
- **Radar de detección de vida** (FINDER): busca víctimas, no rastrea beacons.

Brecha: no existe una solución barata, sin infraestructura y probada para posición absoluta dentro de estructuras.

## Decisiones derivadas

- Arquitectura en tres capas (contabilidad, ubicación gruesa, búsqueda RIT tipo AirTag).
- Meshtastic LoRa 915–928 MHz, región ANZ, ≤ 27 dBm EIRP, canal privado, preset MediumFast/ShortFast.
- Ancla de acceso BLE + UWB para entradas y salidas en estructurales.
- UWB (Qorvo) para distancia y ángulo en la fase cerca del RIT.
- Wearable autónomo, en pechera o arnés del ERA; casco descartado (MSA).
- Ensayos térmicos en horno (Clases I y II de NIST) antes de la casa de humo.

## Regulación verificada

- Resolución 1985 de SUBTEL: LoRa 915–928 MHz ≤ 500 mW; UWB portátil "de mano" permitido dentro y fuera a −41,3 dBm/MHz; UWB interior solo en recintos cerrados; certificación para comercializar o ceder.
- Wearable y ancla no calzan limpio en las categorías UWB: se tramitará el Permiso de Servicios Limitados Experimentales.

## Hipótesis

- **H1:** entrega de posiciones forestales ≥ 95 % con 20 nodos.
- **H2:** ancla de acceso ≥ 99 % de coincidencia con el control manual.
- **H3:** el RIT localiza más rápido con el receptor UWB (A/B).
- **H4:** piso correcto por barómetro ≥ 90 %.
- **UX:** SUS ≥ 70 con comandantes de incidente.

Plan completo: `docs/plan-de-desarrollo.md`.
