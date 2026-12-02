# Presentación de LoRa Beacon

Presentación web y animada del proyecto: idea, dispositivo, funcionamiento físico y lógico, y software. No forma parte del sistema; es material para exponerlo.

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
| 1 | `src/escenas/EscenaMapa.svelte` | Mapa topográfico (`src/lib/topografia.ts`), 12 beacons en 3 cuadrillas con un evento cada una, contador 0→12, zoom ultralento y leve (12 s), interferencia desde los 8,8 s hasta apagarse |
| 2 | `src/escenas/EscenaAnillos.svelte` | "LoRa Beacon" entre anillos; a los 2,3 s se abre un agujero desde el centro (0,95 s) |
| 3 | `src/escenas/EscenaPortada.svelte` | Portada: índice, titular, adelanto animado de la interfaz (`src/lib/AdelantoCI.svelte`) y esquema de la malla (`src/lib/EsquemaMalla.svelte`) |

Controles: el botón de arriba al centro, Espacio, Enter o → saltan a la portada. En la portada, el mismo botón o R repiten el intro.

## Reglas

- **Sin internet.** Fuentes, mapas, modelos y datos van empaquetados aquí. Nada se pide a un CDN.
- **Colores de estado y mapa.** Salen de `web/src/lib/styles/tokens.css` (se importa directo, modo oscuro). No se copian ni se inventan.
- **Formas de los beacons.** Iguales a las de la interfaz (`web/src/lib/map/MapaGrilla.svelte`).
- **Datos.** Solo datos de demostración inventados, nunca datos reales de voluntarios.
- **Referencias visuales.** Viven en `referencias/` (raíz del repo, ignorada por git). Son material de terceros: se extraen criterios, no se copian.

## Stack

Svelte 5, Vite y TypeScript, igual que `web/` pero sin Tailwind (la presentación es casi toda animación con CSS propio). Las dependencias para el modelo 3D y los mapas reales se agregan cuando lleguemos a esas escenas.
