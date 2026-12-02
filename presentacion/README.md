# Presentación de LoRa Beacon

Presentación web y animada del proyecto para el comandante y el superintendente del Cuerpo de Bomberos de Peñaflor: máximo 10 minutos, con tiempo para validación y conversación. No forma parte del sistema; es material para exponerlo.

## Uso

```bash
cd presentacion
npm install
npm run dev      # desarrollo
npm run build    # versión final en dist/, abre sin internet con `npm run preview`
```

## Intro (hecho)

| Escena | Archivo | Qué pasa |
|---|---|---|
| 1 | `src/escenas/EscenaMapa.svelte` | Mapa topográfico (`src/lib/topografia.ts`), 12 beacons en 3 cuadrillas con un evento cada una, contador 0→12, zoom ultralento y leve (12 s), cada elemento parpadea y se apaga por su cuenta entre los 8,4 y los 11,3 s; mapa visto en diagonal |
| 2 | `src/escenas/EscenaAnillos.svelte` | "LoRa Beacon" entre anillos; a los 2,3 s se abre un agujero desde el centro (0,95 s) |
| 3 | `src/escenas/EscenaPortada.svelte` | Portada: índice, titular, adelanto animado de la interfaz (`src/lib/AdelantoCI.svelte`) y esquema de la malla (`src/lib/EsquemaMalla.svelte`) |

## Secciones (placeholders)

Definidas en `src/lib/secciones.ts` (titular, guion, tiempo, qué irá en el recuadro visual y qué falta) y mostradas por `src/escenas/EscenaSeccion.svelte`. Las animaciones se construyen una a una.

| # | Sección | Tiempo | Visual previsto | Falta |
|---|---|---|---|---|
| 1 | La idea | 1:00 | Línea de versiones V1 → V3 | El problema hoy, descrito por el autor |
| 2 | El dispositivo | 1:15 | Modelo 3D desde un `.stl`, gira con el mouse | El archivo `.stl` |
| 3 | Cómo funciona | 1:15 | Un beacon que pasa por cada estado | |
| 4 | Hasta el gateway | 1:15 | Esquema de la malla a pantalla completa | |
| 5 | El software | 2:00 | Demo en vivo de la interfaz real (`http://localhost:8000`) | Mapa de Peñaflor en PMTiles |
| 6 | Conversación | 0:45 | Lo que necesitamos validar | |

## Controles

| Dónde | Teclas |
|---|---|
| Intro | Botón de arriba al centro, Espacio, Enter o → saltan a la portada |
| Portada | → / Espacio / Enter comienzan; R o el botón repiten el intro; el índice, "Comenzar" y las píldoras llevan a cada sección |
| Secciones | → / Espacio / AvPág avanzan; ← / RePág retroceden; 1–6 saltan; Inicio o Esc vuelven a la portada; el logo también |

## Reglas

- **Sin internet.** Fuentes, mapas, modelos y datos van empaquetados aquí. Nada se pide a un CDN.
- **Colores de estado y mapa.** Salen de `web/src/lib/styles/tokens.css` (se importa directo, modo oscuro). No se copian ni se inventan.
- **Formas de los beacons.** Iguales a las de la interfaz (`web/src/lib/map/MapaGrilla.svelte`).
- **Datos.** Solo datos de demostración inventados, nunca datos reales de voluntarios.
- **Referencias visuales.** Viven en `referencias/` (raíz del repo, ignorada por git). Son material de terceros: se extraen criterios, no se copian.

## Stack

Svelte 5, Vite y TypeScript, igual que `web/` pero sin Tailwind (la presentación es casi toda animación con CSS propio). Las dependencias para el modelo 3D y los mapas reales se agregan cuando lleguemos a esas escenas.
