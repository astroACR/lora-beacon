# Presentación de LoRa Beacon

Presentación web y animada del proyecto para el comandante y el superintendente del Cuerpo de Bomberos de Peñaflor: máximo 10 minutos, con tiempo para validación y conversación. No forma parte del sistema; es material para exponerlo.

## Uso

```bash
cd presentacion
npm install
npm run dev      # desarrollo
npm run build    # versión final en dist/, abre sin internet con `npm run preview`
```

Para la demo en vivo dentro de la sección **El software**, levanta el servidor local desde la raíz del repositorio con la escena de Peñaflor (Sector Pelvín):

```powershell
uv run --project server lora-beacon --demo --escena penaflor
```

## Intro

| Escena | Archivo | Qué pasa |
|---|---|---|
| 1 | `src/escenas/EscenaMapa.svelte` | Mapa topográfico (`src/lib/topografia.ts`), 12 beacons en 3 cuadrillas con un evento cada una, contador 0→12, zoom ultralento y leve (12 s), cada elemento parpadea y se apaga por su cuenta entre los 8,4 y los 11,3 s; mapa visto en diagonal |
| 2 | `src/escenas/EscenaAnillos.svelte` | "LoRa Beacon" entre anillos; a los 2,3 s se abre un agujero desde el centro (0,95 s) |
| 3 | `src/escenas/EscenaPortada.svelte` | Portada: índice, titular, adelanto animado de la interfaz actual (`src/lib/AdelantoCI.svelte`) y esquema de la malla (`src/lib/EsquemaMalla.svelte`) |

## Secciones

Definidas en `src/lib/secciones.ts` (titular, puntos de proyección, tiempo, notas del expositor y fuentes) y mostradas por `src/escenas/EscenaSeccion.svelte` con transición atmosférica (`src/escenas/TransicionEscena.svelte`).

| # | Sección | Tiempo | Visual implementado | Archivo |
|---|---|---|---|---|
| 1 | La idea | 1:00 | Contraste "Hoy en terreno" vs "LoRa Beacon" y evolución V1 → V2 → V3 | `src/escenas/secciones/VisualIdea.svelte` |
| 2 | El dispositivo | 1:15 | Diagrama técnico isométrico SVG con inclinación al mouse, rótulos de partes y pestañas Rev A / B / C | `src/escenas/secciones/VisualDispositivo.svelte` |
| 3 | Cómo funciona | 1:15 | Beacon sobre mapa topográfico recorriendo 6 estados (`OK`, `Sin reporte`, `Inmóvil`, `Apagado térmico`, `Mayday 2 s`, `Cancelado 5 s`) | `src/escenas/secciones/VisualFuncionamiento.svelte` |
| 4 | Hasta el gateway | 1:15 | `EsquemaMalla` a pantalla completa con 3 modos (La infraestructura retransmite, Repetidor en quebrada, Mayday + confirmación y respaldo) + gateway USB | `src/escenas/secciones/VisualMalla.svelte` |
| 5 | El software | 2:00 | Detección de `http://localhost:8000/api/salud`: embebe la interfaz real con pantalla completa o cae a `AdelantoCI` actualizado (`D89–D93`, Compañía/Cuadrilla, `+N sin equipo`, `P7` operativa), más pie con capacidades clave | `src/escenas/secciones/VisualSoftware.svelte` |
| 6 | Conversación | 0:45 | Pedido a Comandancia (`G0 · T0.2`, `T0.7`) y 5 puntos operativos a validar | `src/escenas/secciones/VisualConversacion.svelte` |

## Controles

| Dónde | Teclas |
|---|---|
| Intro | Botón de arriba al centro, Espacio, Enter o → saltan a la portada |
| Portada | → / Espacio / Enter comienzan; R o el botón repiten el intro; el índice, "Comenzar" y las píldoras llevan a cada sección |
| Secciones | → / Espacio / AvPág avanzan; ← / RePág retroceden; 1–6 saltan; N alterna notas del expositor (tiempos y fuentes); Inicio o Esc vuelven a la portada (Esc cierra primero pantalla completa o notas) |

## Reglas

- **Sin internet.** Fuentes, mapas y datos van empaquetados aquí. Nada se pide a un CDN.
- **Colores de estado y mapa.** Salen de `web/src/lib/styles/tokens.css` (se importa directo, modo oscuro). No se copian ni se inventan.
- **Formas de los beacons y de infraestructura.** Iguales a las de la interfaz (`web/src/lib/map/Mapa.svelte`).
- **Datos.** Solo datos de demostración inventados, nunca datos reales de voluntarios.
- **Referencias visuales.** Viven en `referencias/` (raíz del repo, ignorada por git). Son material de terceros: se extraen criterios, no se copian.

## Stack

Svelte 5, Vite y TypeScript, igual que `web/` pero sin Tailwind (la presentación es animación con CSS y SVG propio).
