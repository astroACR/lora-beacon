# AGENTS.md: reglas comunes para agentes de código en LoRa Beacon

Este archivo lo leen **todos** los agentes que trabajan en el repo: Google Antigravity lo carga solo y Claude Code lo importa desde `CLAUDE.md`. Es la única copia de las reglas; no las dupliques en otro archivo. Cambiarlo requiere una decisión `D##` de Diego.

## El proyecto en tres líneas

Sistema autónomo, sin internet, que le da al comandante del incidente (CI) la contabilidad automática del personal desplegado: quién está, desde cuándo, en qué estado y con qué tarea. Complementa el SCI y el PASS; no los reemplaza. Enfoque **Producto Primero** (`D97`): prioridad V1 operativa E2E (`RAK4631` + servidor + APK tablet + carcasa real); V2 (barómetro) y V3 (UWB RIT, PCB Rev B) quedan para después. El autor, Diego Acuña, es bombero voluntario.

## Fuentes y jerarquía

1. **ERS Viva en Notion** ([Centro de Proyecto](https://app.notion.com/p/42c7541cea5981d6b6fbc67f675f19c3)): manda en requisitos, decisiones (`D1–D133+`, base Decisiones / Anexo F), hitos y tareas.
2. **El código del repo** manda en los hechos de lo implementado.
3. **`docs/agentes/`** dice qué pasó entre sesiones y en qué estado quedó todo (ver protocolo).
4. Los demás documentos de `docs/` son técnicos y **pueden estar atrasados** respecto de las decisiones desde `D98` (informe de reconciliación del 17-12-2026, ver `B-0000`). Ante una diferencia con Notion, manda Notion; anótala, no la "corrijas" en el código.

## Protocolo de sesión (obligatorio, `D105`, `D110`)

Los agentes **nunca trabajan al mismo tiempo**. El turno pasa de uno a otro solo cuando Diego lo cierra.

**Al empezar:**
1. Lee `docs/agentes/ESTADO.md` y las **últimas 3 entradas** de `docs/agentes/BITACORA.md`.
2. Si `ESTADO.md` dice **Turno: abierto** (de otro agente o de una sesión anterior), **no empieces**: pídele a Diego que cierre ese turno y anota su confirmación.
3. Corre `git status --short` y `git log --oneline <commit de la última entrada>..HEAD`. Si hay commits o cambios **sin entrada en la bitácora**, son cambios huérfanos: detente, resúmelos y pregúntale a Diego qué son antes de seguir (los cambios manuales los registra Diego; si no lo hizo, pregunta).
4. Confirma con Diego la tarea (`T#.#`), la fase y las `D##` que aplican. Escribe en `ESTADO.md`: `Turno: abierto por <agente> desde <fecha hora>`.

**Durante:**
- Un commit por tema o decisión, con el formato de abajo (`D105`).
- No adelantes fases; si ocurre, se anota como desviación en el plan y en la bitácora (`D105`).
- **Nunca borres, muevas ni vacíes un documento** sin que Diego lo pida por escrito en la sesión; anótalo en la entrada.
- Si algo exige una decisión nueva, detente y redáctala como borrador `D##` para Diego; no la implementes.
- Diego hace el push. Tú dejas commits locales.

**Al cerrar (aunque la sesión quede a medias):**
1. Agrega una entrada al final de `docs/agentes/BITACORA.md` con la plantilla de ese archivo. Nunca edites entradas anteriores.
2. Reescribe `docs/agentes/ESTADO.md`.
3. **Pídele a Diego que cierre el turno** ("¿Cierro el turno de <agente>?"). Solo con su confirmación escribe `Turno: cerrado por Diego <fecha hora>; <agente> no retoma este trabajo`. Sin confirmación queda `Turno: abierto — pendiente de cierre`, y el siguiente agente no empieza hasta que Diego lo cierre.

## Formato de commit

```
tipo(área): resumen corto en español

D99, D105 · T1.6 · FW3 · B-0007
Agente: antigravity | claude-code
```

`tipo`: feat, fix, docs, refactor, test, chore. `área`: server, web, fw, proto, hw, docs, config, agentes. Si no toca ninguna decisión, escribe `sin D##`.

## Lenguaje unificado

- **Identificadores, siempre tal cual:** `D##` (decisión en Notion), `T#.#` (tarea), fases `P0–P9` (servidor/UI) y `FW0–FW7` (firmware), `B-01..B-11` (pruebas de banco), `C-###` (hallazgo del informe de reconciliación 17-12), `B-####` (entrada de bitácora), requisitos `SIS-*`, `SW-*`, `PCB-*`.
- **Confianza:** `verificado` (comando o `archivo:línea`), `inferencia`, `por verificar`.
- **Estado de una pieza:** `diseñado` (hay decisión) → `implementado` (hay código) → `probado` (pasó su criterio de aceptación). No los mezcles.
- **Dominio:** CI, PM (puesto de mando), SCI, cuadrilla, mayday, wearable, repetidor, gateway, Formato 1/2/3. Un término por cosa: "repetidor" en texto; `ROUTER` solo como rol de Meshtastic.
- Español chileno con "tú".

## Cómo trabajar

- Corrige las ideas incorrectas, cita fuentes y marca la confianza.
- No cambies decisiones ni alcance sin preguntar. Cada decisión nueva va como fila nueva en Decisiones (Notion); nunca se edita una existente.
- Los requisitos no dependen de la plataforma: un hardware nuevo es una ficha nueva (Anexo A), no requisitos nuevos.
- Trabaja por tarea del catálogo de hitos. Servidor e interfaz: una fase de `docs/plan-prototipo-ci.md` por sesión; al cerrarla, marca su casilla (sección 8) y anota desviaciones (sección 10).
- Si algo es ambiguo o está en Pendientes, detente y pregunta.
- Al terminar una tarea, verifica su criterio de aceptación y deja el resultado en la bitácora.

## Reglas técnicas vigentes

- **Stack (`D39`):** `server/` FastAPI + uvicorn + aiosqlite (sin ORM, migraciones SQL con `PRAGMA user_version`) + `meshtastic` + `utm`; `web/` Svelte 5 + Vite + TypeScript + Tailwind v4 + MapLibre GL/PMTiles; SSE + REST. Sin nube ni CDN: nada sale de la red local. Toda dependencia nueva se justifica.
- **Clientes (`D40`):** laptop en `http://localhost`; tablet con APK Capacitor (`web/android/`) que encuentra el servidor por mDNS con QR de respaldo. La llave de firma nunca va al repo.
- El estado de los bomberos lo calcula el motor del servidor; la interfaz no lo deriva.
- **Firmware:** Meshtastic 2.7.26 (`D21`), región ANZ, preset **ShortSlow** (`D98`), wearables en `CLIENT_MUTE`, solo repetidores `ROUTER` y gateway enrutan. Nunca el canal por defecto. Mensajes propios en el puerto 300 con `proto/lorabeacon.proto` (**Formato 3**, retrocompatible con los formatos 1 y 2: `D60–D62`, `D91`, `D99`, `D125`); ese archivo es el contrato firmware ↔ servidor y no cambia sin decisión nueva.
- **Selector de 2 posiciones (`D37`):** nodo e infraestructura; en infraestructura es gateway solo con USB de datos al servidor (`D76`, `D99`), si no, repetidor.
- **Mayday (`D103`):** el pulsador no tiene ninguna función de apagado; FW3 no se monta sobre el botón de usuario de Meshtastic. El nodo se enciende y apaga con la tapa de la batería (`D130`).
- **Calor (`D118`, `D125`, `D126`, `D129`):** la temperatura no viaja por radio. La protección es local en el firmware, el nodo avisa "apagado térmico" antes de apagarse y el CI lo ve como "Apagado por calor" (aviso, no mayday). Con un mayday activo el nodo no se apaga por calor.
- **Servidor detenido (`D104`):** banner fijo "contabilidad detenida".
- **Modo sombra (`D97`, `D107`):** `modo_sombra_defecto = true` en `config/parametros.toml`; siempre visible en la interfaz (`SIS-SEG-01`) y marcado en todas las exportaciones.
- **Carcasa (`D108`):** a incidentes reales solo con caja IP67 de alta resistencia térmica; la Rev A impresa es para banco y ejercicios.
- **Datos personales (`D101`, `D106`):** nunca al repo ni a Notion. BD, `token_pm.local` y exportaciones viven en `data/` (ignorada). La clave del canal va en `*.local.*` o variable de entorno. Las exportaciones institucionales son nominales; la anónima (`--exportar-anonimo`) va sin texto libre y con la llave aparte.
- La maqueta `artifacts/` se eliminó el 02-12-2026; la referencia visual es `web/` (tokens en `web/src/lib/styles/tokens.css`). Diego maneja `artifacts/`: no la toques.

## Documentos técnicos según la tarea

`docs/plan-prototipo-ci.md` (servidor e interfaz, fases P), `docs/plan-firmware.md` (fases FW, pruebas de banco), `docs/bitacora-ui.md` (registro de cambios de la interfaz), `docs/handoff-firmware.md`, `docs/handoff-pcb-revb.md`, `docs/protocolo-nodo-no-identificado.md`, `proto/lorabeacon.proto`. Procedimientos repetibles en `.agents/skills/` (`analisis-integral`, `sincronizar-notion`).
