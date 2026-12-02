# maps/: mapas offline

Mapas de la jurisdicción y de la zona de apoyo, descargados antes del incidente (SW-UI-04). Cada zona tiene tres archivos (D85):

| Archivo | Contenido | Origen y licencia |
|---|---|---|
| `<zona>.base.pmtiles` | Teselas vectoriales: caminos, senderos, cursos de agua, uso de suelo urbano y nombres (zoom 0–15) | OpenStreetMap, recorte del build diario de Protomaps (basemap v4). ODbL 1.0: exige atribuir a OpenStreetMap |
| `<zona>.terreno.pmtiles` | Relieve en teselas WebP de 512 px, codificación terrarium (zoom 0–12). La interfaz dibuja con él las curvas de nivel y el sombreado | Mapterhorn; en Chile, Copernicus DEM GLO-30 (30 m). Licencia libre de Copernicus, con atribución |
| `<zona>.json` | Origen, licencia, atribución, fecha, recuadro, codificación y tamaño de tesela | Lo escribe el script |

No se versionan: los tres están en `.gitignore`. El servidor los sirve con peticiones Range (`GET /mapas/<archivo>`) y los lista en `GET /api/mapas`. Con `--mapas <carpeta>` se usa otra carpeta.

## Generar una zona

Requiere internet una sola vez y la herramienta `pmtiles` ([go-pmtiles](https://github.com/protomaps/go-pmtiles/releases), BSD-3; en Windows, `go-pmtiles_<versión>_Windows_x86_64.zip`). Desde la raíz del repositorio:

```powershell
uv run --project server python scripts/generar_mapa.py --zona padre-hurtado --nombre "Padre Hurtado" `
    --bbox=-70.88,-33.63,-70.72,-33.50 --pmtiles C:\herramientas\pmtiles.exe
```

El recuadro va en grados WGS-84: oeste, sur, este, norte. Escribe `--bbox=` con el signo igual, porque los valores negativos se confundirían con opciones.

## Qué zona se muestra

- Con posiciones, la interfaz muestra la zona que contiene su centro (la más chica, si hay varias).
- Sin posiciones, la más grande.
- Si ninguna zona contiene las posiciones, o el archivo no carga, usa la grilla UTM WGS-84 (D36), sin errores.

## Zonas generadas (02-12-2026)

| Zona | Recuadro | Tamaño | Uso |
|---|---|---|---|
| `padre-hurtado` | −70,88, −33,63, −70,72, −33,50 | 4,4 + 2,3 MB | Zona de prueba (comuna de Padre Hurtado con margen). Por revisar con el autor si cubre Las Violetas |
| `escenario-demo` | −70,70, −33,345, −70,634, −33,29 | 1,3 + 1,9 MB | Recuadro del escenario simulado (`--demo`), para verlo sobre relieve real |

Build de Protomaps usado: 20261201. Las zonas se pueden volver a generar en cualquier momento con el script.
