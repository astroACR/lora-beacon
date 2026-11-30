# web/: interfaz del CI

Svelte 5 + Vite + TypeScript + Tailwind v4, todo empaquetado localmente (sin CDN). MapLibre GL + PMTiles para el mapa offline, con grilla UTM propia. El build (`web/dist`) lo sirve `server/`.

| Carpeta | Contenido |
|---|---|
| `src/lib/styles/` | Tokens de diseño U2 portados de `artifacts/maqueta-ci-referencia.html` (claro y oscuro) |
| `src/lib/components/` | Barra superior, banner de mayday, fila de bombero, encabezado de cuadrilla, íconos por forma, modales, toasts |
| `src/lib/screens/` | Perfil, enlace previo, vista operativa, vista técnica RF, cierre y reproducción |
| `src/lib/stores/` | Estado reactivo alimentado por la API (`/api/estado` + SSE) |
| `src/lib/api/` | Cliente REST + SSE con reconexión |
| `src/lib/map/` | MapLibre, capa de grilla UTM, marcadores y rastros |
| `tests/` | Playwright: 20 bomberos sin desplazamiento a 1280 × 800 y 1180 × 820 |
| `capacitor.config.ts`, `android/` | App Android de la tablet (D40, fase P5b): trae `dist/` incluida y encuentra el servidor por mDNS, con un QR de respaldo |

## Cómo correrlo

Requiere Node 22 y npm 10. Desde `web/`:

```powershell
npm install
npm run dev        # Vite en http://localhost:5173; reenvía /api al servidor local
npm run check      # svelte-check (falla también con advertencias)
npm run build      # genera dist/, que sirve FastAPI
npm run test:e2e   # Playwright contra FastAPI sirviendo dist/ (la primera vez: npx playwright install chromium)
```

Tokens: `src/lib/styles/tokens.css` es copia textual de la maqueta; `src/app.css` los expone a Tailwind con `@theme inline` (por ejemplo `bg-lienzo`, `text-primario`, `border-suave`, `bg-mayday`, `bg-institucional`). El tema se cambia con `data-theme` en `<html>`.

## Dos clientes (D40)

- **Laptop:** navegador en `http://localhost`; FastAPI sirve `dist/`.
- **Tablet Android:** APK de Capacitor instalada a mano (habilita "instalar apps de origen desconocido"). La llave de firma va fuera del repositorio y con respaldo.

La URL base de la API es configurable. Lo nativo (pantalla encendida, audio sin gesto, mDNS, QR) va detrás de una capa que en el navegador se degrada sin errores. La guía de instalación de la APK se escribe en P5b.

Referencia visual: `artifacts/maqueta-ci-referencia.html`. Plan: `docs/plan-prototipo-ci.md`.
