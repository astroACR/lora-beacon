# web/: interfaz del CI

Svelte 5 + Vite + TypeScript + Tailwind v4, todo empaquetado localmente (sin CDN). MapLibre GL + PMTiles para el mapa offline (P6), con grilla UTM propia. El build (`web/dist`) lo sirve `server/`.

| Carpeta | Contenido |
|---|---|
| `src/lib/styles/` | Tokens de diseño U2 (claro y oscuro), portados de la maqueta (eliminada el 02-12; en el historial de git) |
| `src/lib/components/` | Barra superior, banner de mayday y su pila, panel de personal, encabezado de cuadrilla, fila de bombero, íconos e insignias por forma, aviso de modo sombra, tarjetas de inspección y de cuadrilla, avisos de la columna del mapa, barra del simulador (`--demo`), modales de P5 (cierre de mayday, cuadrilla, nodo tardío, quitar, cambiar equipo, identificar, disolver) y toasts |
| `src/lib/screens/` | Perfil, enlace previo y vista operativa (P4); vista técnica RF y cierre en P7 |
| `src/lib/stores/` | `servidor.svelte.ts` (foto + SSE con seq, reloj del servidor, aviso de SIS-INT-04), `sesion.svelte.ts` (perfil, tema, pantalla), `modal.svelte.ts` (el modal abierto) y toasts |
| `src/lib/api/` | Tipos del contrato B4 y cliente REST (cabecera `X-Perfil`) |
| `src/lib/map/` | Mapa provisional: SVG con la grilla UTM y marcadores por forma (P4). MapLibre, teselas y rastros en P6 |
| `src/lib/audio.svelte.ts` | Beep del mayday y de la cancelación (Web Audio), desbloqueado con un gesto (A20, D45) |
| `src/lib/plataforma.ts` | Capa de lo nativo (D40): en el navegador, URL del mismo origen y sin audio sin gesto; la app la reemplaza en P5b |
| `tests/` | Playwright contra servidores reales |
| `capacitor.config.ts`, `android/` | App Android de la tablet (D40, fase P5b) |

## Cómo correrlo

Requiere Node 22 y npm 10. Desde `web/`:

```powershell
npm install
npm run dev        # Vite en http://localhost:5173; reenvía /api al servidor local
npm run check      # svelte-check (falla también con advertencias)
npm run build      # genera dist/, que sirve FastAPI
npm run test:e2e   # Playwright (la primera vez: npx playwright install chromium)
```

Para ver la interfaz con datos: `uv run lora-beacon --demo` en `server/` y abrir `http://localhost:8000`.

Tokens: `src/lib/styles/tokens.css` es copia textual de la maqueta; `src/app.css` los expone a Tailwind con `@theme inline` (por ejemplo `bg-lienzo`, `text-primario`, `border-suave`, `bg-mayday`, `bg-institucional`) y quita la paleta por defecto de Tailwind, así que ninguna utilidad puede usar un color que no sea un token. El tema se cambia con `data-theme` en `<html>`.

## Pruebas (Playwright)

- `playwright.config.ts` levanta el servidor **sin** `--demo` en el puerto 8765, con `data/ui-prueba.db` recreada por `scripts/sembrar_equipos.py` (wearables ficticios LB-01 a LB-05). Lo usan `sin-red.spec.ts` y `enlace-previo.spec.ts`.
- Las pruebas en modo demo (`operativa.spec.ts`, `audio.spec.ts`) levantan cada una su propio servidor con `tests/servidor.ts`: puerto libre y BD `data/demo-pw-<puerto>.db`, que se borra al terminar. Así corren en paralelo sin tocar `data/demo.db`.
- Las capturas para comparar con la maqueta quedan en `test-results/capturas/` (ignorada por git).

## Dos clientes (D40)

- **Laptop:** navegador en `http://localhost`; FastAPI sirve `dist/`.
- **Tablet Android:** APK de Capacitor instalada a mano (habilita "instalar apps de origen desconocido"). La llave de firma va fuera del repositorio y con respaldo.

La URL base de la API es configurable (`src/lib/plataforma.ts`). Lo nativo (pantalla encendida, audio sin gesto, mDNS, QR) va detrás de esa capa, que en el navegador se degrada sin errores. La guía de instalación de la APK se escribe en P5b.

Referencia visual: la propia interfaz (la maqueta se eliminó tras P5; sigue en el historial de git). Plan: `docs/plan-prototipo-ci.md`.
