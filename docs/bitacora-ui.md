# Bitácora de la interfaz del CI (LoRa Beacon)

Registro de **todos los cambios de la interfaz** del sistema: `web/` (laptop y tablet), la app Android (`web/android/`) y lo que cambia en pantalla por una decisión del servidor. Reemplaza al traspaso de UI (`handoff-ui.md`) desde el 22-12-2026 (`D127`, limpieza de documentos obsoletos).

**Cómo se usa.**
- Una entrada por cambio visible o por decisión que cambia la interfaz, al final del registro. No se editan entradas anteriores; una corrección es una entrada nueva.
- Manda la ERS Viva en Notion (requisitos SW-UI, SIS-UI y decisiones `D##`). Si una entrada choca con Notion, manda Notion: anota la diferencia, no la corrijas en el código.
- La referencia visual es el código: tokens en `web/src/lib/styles/tokens.css` y componentes en `web/src/lib/`.

**Plantilla de entrada.**

```
### AAAA-MM-DD · resumen corto
- Qué cambió en pantalla:
- Por qué: D## · requisito · hallazgo C-###
- Archivos: web/src/...
- Commit · entrada de bitácora técnica (B-####) · agente
```

## Registro

Las decisiones de interfaz del 27-11 al 09-12-2026 están en **Antecedentes**, más abajo, tal como quedaron en el traspaso.

### 2026-12-17 · Modo sombra configurable, token LAN y audio en dos pantallas
- Qué cambió en pantalla: el modo sombra se elige al abrir el incidente (`Prelink`); emparejamiento y rotación del token por QR en la vista RF y en la tablet; sonido del mayday también en la Pantalla 2; barra superior ajustada a 360 px; cierre del incidente con carga desacoplada.
- Por qué: `D97`, `D100`, `D101`.
- Archivos: `Prelink.svelte`, `PanelRF.svelte`, `TopBar.svelte`, `Closed.svelte`, `audio.svelte.ts`, `plataforma.ts` y otros.
- Commit `f8d7de6` (Antigravity, antes del método de agentes).

### 2026-12-21 · Banner "contabilidad detenida" y aviso de mayday dañado
- Qué cambió en pantalla: banner fijo si el procesador del servidor se detiene; aviso en la columna de avisos cuando llega un mayday dañado; conteo de paquetes descartados en la vista RF.
- Por qué: `D104`, `D112` (fase P9a).
- Archivos: `App.svelte`, `AvisosColumna.svelte`, `PanelRF.svelte`, `vista.ts`, `servidor.svelte.ts`.
- Commit `4fac985` · B-0004 · claude-code.

### 2026-12-21 · Token del PM en mapas, plantilla y simulador
- Qué cambió en pantalla: nada en el diseño. Con `--lan`, los mapas, la plantilla `.xlsx`, la importación del Cuerpo y la barra del simulador envían el token; el laptop lo carga solo. El texto de ejemplo del modal de nodo tardío usa un nombre ficticio.
- Por qué: `D113`, `D115`, C-040, C-051 (fase P9b).
- Archivos: `cliente.ts`, `Mapa.svelte`, `ModalCuerpo.svelte`, `BarraSimulador.svelte`, `ModalLateNode.svelte`.
- Commits `c7c6df1` y `405a3f0` · B-0005 · claude-code.

### 2026-12-22 · El traspaso de UI pasa a ser esta bitácora
- Qué cambió: `docs/handoff-ui.md` se renombra a `docs/bitacora-ui.md`; su contenido anterior queda en Antecedentes. Se quita el prompt para retomar el chat de diseño, que ya no existe.
- Por qué: `D127`.
- Pendientes de interfaz ya decididos y aún no implementados (fase P9): apagado térmico en lugar de la alerta térmica (`D118`, `D125`, `D126`), contadores visibles en todos los anchos (`D119`), marca de modo sombra en todas las exportaciones (`D107`).

### 2026-12-22 · Contadores en la tablet, errores del .xlsx y "sin dato" en la reproducción
- Qué cambió en pantalla: los contadores de la barra (OK, alerta, mayday, sin equipo) se ven desde 800 px; bajo 1280 px van compactos (punto, triángulo o signo y el número; sin equipo como `+N`). Bajo 800 px siguen ocultos para no recortar el aviso de modo sombra. Importar el `.xlsx` del Cuerpo muestra el mensaje del servidor cuando falla (por ejemplo, "Empareja este dispositivo" con el token vencido). La reproducción del cierre dibuja en gris ("sin dato") a un bombero sin estado, en vez de verde.
- Por qué: `D119` · C-043, C-040, C-058 (fase P9c).
- Archivos: `web/src/lib/components/TopBar.svelte`, `web/src/lib/components/ModalCuerpo.svelte`, `web/src/lib/api/cliente.ts`, `web/src/lib/screens/Closed.svelte`, `web/src/lib/map/Mapa.svelte`.
- Commit `feat(web)` de P9c · B-0007 · claude-code.

### 2026-12-26 · "Apagado por calor" reemplaza a la alerta térmica
- Qué cambió en pantalla: el estado "Térmica" pasa a "Apagado por calor" (insignia ámbar; el rombo del mapa y de la lista dice "Equipo apagado por calor — controlar por radio") y sigue contando como "en alerta". Sale la columna "Temp" de la Vista RF y la temperatura de la tarjeta de inspección. En la barra del simulador, "Térmica" y "Se enfría" pasan a "Apagado por calor" y "Vuelve a encender".
- Por qué: D125 (la temperatura no viaja por radio) · D126 (apagado térmico en la prioridad de estados) · D118
- Archivos: web/src/lib/components/{StatusBadge,StatusIcon,PanelRF,TarjetaInspeccion,FirefighterRow,PanelPersonal,ModalLateNode,BarraSimulador}.svelte, web/src/lib/map/Mapa.svelte, web/src/lib/vista.ts, web/src/lib/api/tipos.ts
- Commit feat(server,web) del 26-12 · B-0009 · claude-code

## Antecedentes: traspaso de diseño (27-11 al 09-12-2026)

Texto del traspaso original, sin cambios salvo el nivel de los títulos. Escrito para un chat de diseño aparte, con estado al 09-12-2026. Algunas cosas ya cambiaron: la alerta térmica (`D118`, `D125`, `D126`) y la maqueta `artifacts/`, que se borró el 02-12.

Autor del proyecto: Diego Acuña (dueño del proyecto y de la cuenta de Figma). Confianza del texto original: "decidido" = lo dijo el usuario; "propuesta" = de Claude, pendiente de confirmar.

### Decisiones (decidido)
- El CI usa el mapa como contabilidad y trazabilidad del personal desplegado: quién está, tiempo de despliegue, estado, tarea asignada. Asignan el CI, el ayudante general y el operador de RF.
- Cuadrillas: seleccionar nodos en el mapa o la lista, agrupar, elegir líder y escribir la tarea a mano (SW-ASG-01, SW-ASG-02).
- 27-11: el sistema complementa el SCI y se enfoca solo en la contabilidad de personal. Al cerrar el incidente exporta SCI 211 y SCI 204 en el formato de Bomberos de Chile (SIS-DAT-02, SW-DAT-03).
- 27-11: el diseño de UI se centra en V1 forestal: sin recambio de ERA, sin equipo RIT, despliegues largos.
- 29-11: recorrido visible de 30 min por defecto (T_rastro), con selector de 30 min, 1 h, 3 h o todo.
- 29-11: "condiciones actuales" = terreno y clima.
- 29-11 (D30): la UX se diseña y prototipa en Figma, en la cuenta del autor, con el plan U0–U6. Desde el 30-11 se trabaja en la cuenta de estudiante del autor.
- 30-11 (D31): cierre del mayday. El bombero cancela con una nueva pulsación de T_cancel (5 s), aceptada pasado T_bloqueo (5 s) desde la activación, también después de que el mayday fue reconocido. El cancelado queda marcado "cancelado por bombero" y, aun así, se cierra en la tablet con el mismo flujo: cualquier perfil elige de forma obligatoria "Confirmado por" (radiofrecuencia, visual, por compañero u otro con texto) y pulsa "Emergencia superada". Reconocer no cierra el mayday. ERS: SIS-UI-06, SIS-CON-10, SIS-CON-11, SW-CON-05.
- 30-11 (D32): la pantalla de enlace de wearables es obligatoria antes de la vista operativa; se enlazan solo los equipos que se activarán, en el cuartel o en el incidente; un nodo que aparece sin enlazar se muestra "sin enlazar" y se enlaza ahí mismo, con nombre y cuadrilla nueva, antes de desplegarse (nunca solo); al recargar se vuelve a la vista operativa tras verificar la conexión con los nodos y las últimas actualizaciones. ERS: SIS-UI-05 (ampliado), SW-UI-07, SW-UI-08, SW-ASG-05.
- 30-11 (D33): zonas de seguridad y rutas de escape fuera de V1 (ver **Brainstorming y Fuera de Alcance** en Notion).
- 30-11 (D34): modos claro y oscuro de alto contraste; rojo institucional solo en identidad, separado del rojo de alarma; mayday con parpadeo (≤ 3 destellos/s, WCAG 2.3.1) y beep no invasivo; lienzo de 1280 × 800 px horizontal, revisado en 1180 × 820. ERS: SW-UI-09, SW-UI-10.
- 30-11 (D35): el clima sale de la estación portátil del puesto de mando (modelo y conexión en **Pendientes y Validación GTO** en Notion). ERS: SW-UI-11.
- 30-11 (D36): coordenadas en UTM con datum WGS-84, estándar operativo nacional; zona y dígitos por validar con el GTO. ERS: SIS-UBI-07, SW-UI-04 (grilla UTM).
- 30-11 (D37): selector de 2 posiciones, nodo e infraestructura; en infraestructura el equipo es gateway con USB de datos y repetidor sin él. Para la UI: la vista técnica de RF y el mapa muestran repetidores y gateway como equipos de infraestructura.
- 30-11 (D38): el ancla de acceso pasa a brainstorming. No hay "última entrada" automática: en V1 la alarma muestra nombre, cuadrilla y última posición. En V2 la entrada y salida de estructuras se registra a mano en la tablet, con hora, acceso y perfil de quien registra, y actualiza el conteo en zona de peligro (SIS-UBI-08).
- 30-11 (D39): stack del prototipo funcional: Svelte 5 + Vite + TypeScript + Tailwind v4 empaquetado, Inter local, MapLibre GL + PMTiles con grilla UTM; SSE + REST hacia el servidor FastAPI. El prototipo porta la maqueta preferida del repo (artifacts/maqueta-ci-referencia.html) con los ajustes A1–A29 de docs/plan-prototipo-ci.md, que también propone cómo cerrar varias brechas de abajo (A8 latido vs posición, A9 tiempo por bombero, A20 sonido al recargar). Los tokens de U2 se copian tal cual al código.
- 30-11 (D40): la tablet usa una app Android (Capacitor) con la interfaz incluida, que encuentra el servidor por mDNS con un QR de respaldo; la laptop abre la interfaz en su navegador por localhost. Sin certificados ni dominio. En la app, la pantalla queda encendida y el audio suena sin toque previo; el chip "Activar sonido" queda solo para el navegador de la laptop. Nuevo aviso aparte "Sin conexión con el servidor · hace X s", con los datos en pantalla marcados como antiguos (SIS-INT-04; A24 del plan del prototipo).
- 01-12 (decisiones de las fases P1–P3 del prototipo y de la revisión antes de P4; copia de la ERS del repositorio, pendientes de conciliar): nodo no identificado con sección propia y banner "Equipo no identificado" (D47, A25); mayday sin incidente visible también en perfil y enlace previo (D48, A26); no se cierra un incidente con maydays sin cerrar (D49, A27); tiempo desplegado por bombero desde "Desplegar" hasta "Replegar", cada despliegue desde cero (D56, D58); el CI ordena las cuadrillas (D57, A28); aviso de cuadrillas desplegadas al cerrar el incidente (D59); desenlazar con motivo y aviso, y "Cambiar equipo" (D63, D68); banners de mayday ordenados por grupo y, dentro de cada uno, el más antiguo arriba (D65); contadores de la barra (D66). La alerta de T_zona se ve en la fila del bombero como el tiempo desplegado en ámbar con un reloj, y "Rotar" sigue en el encabezado de la cuadrilla.
- 04-12 (Rediseño operativo CBP Peñaflor — actualiza D32):
  - **Nodos sin caracterizar como norma**: la pantalla inicial pasa a ser *"Apertura de Incidente"* (configuración + estado del gateway + resumen informativo de beacons detectados por compañía). El botón **"Iniciar Vista Operativa →"** queda habilitado inmediatamente al abrir el incidente, sin exigir enlaces previos. Cualquier wearable que transmita (`X10+`, 6 compañías de CBP Peñaflor) entra al instante a las vistas operativas y es elegible para cuadrillas.
  - **Identidad en 3 capas**: (1) `node_id` con prefijo de compañía (`X10+`, única constante fija), (2) caracterización opcional por `numero_servicio` (cruzado contra padrón offline SQLite `voluntarios` para obtener nombre, compañía, rango y especialidades; **sin datos médicos**), (3) asignación a cuadrilla opcional e independiente (caracterizar nunca obliga a asignar cuadrilla).
  - **Colores oficiales de Compañía (CBP Peñaflor)**: 1ª Azul Marino (`#1B3A6B`), 2ª Rojo (`#C81E1E`), 3ª Celeste (`#38BDF8`), 4ª Borgoña (`#7A1C3A`), 5ª Verde Bosque (`#1E5631`), 6ª Negra (`#111827`). Se usan en encabezados de compañía y como acento/punto discreto en tarjetas de oficiales e inspección; **nunca** reemplazan el color/forma de estado en el mapa.
  - **Mapa Principal (Panel 1)**: lista derecha de 480 px con switch **`[ Por Compañía | Por Cuadrilla ]`** (por defecto *Por Compañía*). En el mapa, los no-oficiales mantienen el marcador compacto de estado actual con tarjeta flotante en `hover` (`node_id` + nombre si está caracterizado) y toggle opcional de etiquetas; **solo los oficiales con voz de mando** (1º Capitán `4X`, 2º Teniente 1º `X01`, 3º Teniente 2º `X02`, 4º Teniente 3º `X03`) usan permanentemente nodo-tarjeta (píldora) con su código radial (`43`, `301`, etc.) respetando la semántica de estado/Mayday. Sin clustering en el mapa.
  - **Panel Personal (Panel 2, reemplaza Panel Cuadrillas)**: vista dividida en 2 columnas (Personal por Compañía a la izquierda, Tablero de Cuadrillas a la derecha), filtros por especialidad (`GTO Forestal`, `Op. Rescate`, `Op. Trauma`, `Inv. Incendios` — **sin tag `ERA`**), drag & drop para todos los beacons (caracterizados o anónimos), tarjeta dropzone **`+ Crear cuadrilla`** y botón **`+ Nueva cuadrilla`** con creación y edición 100 % inline (**sin modal de creación de cuadrilla**).
  - **Notificaciones discretas y cierre no bloqueante**: avisos agrupados mínimos para nodos sin caracterizar, sugerencias de restauración tras reinicio de wearable y conflictos telemetría vs. manual. Al cerrar el incidente, si quedan nodos sin caracterizar se muestra un aviso no bloqueante y se exportan en SCI 211 / SCI 204 como `Sin caracterizar (<Cía> · Nodo <ID>)` conservando todos los tiempos y posiciones.
- 09-12 (`D94`, enmienda `D34`): paleta oscura **Carbón Neutro** de alto contraste (`gris/950 #0A0A0A`, `gris/900 #141414`, `gris/800 #202020`, `gris/700 #404040`, `gris/500 #737373`, `gris/300 #C2C2C2`, mapa `#121212 / #292929`), manteniendo alertas, estados, identidad institucional (`SW-UI-10`) y colores de compañía (`D90`/`D92`), con texto adaptativo de contraste WCAG en encabezados de compañía (`#0A0A0A` sobre colores claros como 3ª Cía `#38BDF8`) y borde sutil para compañías oscuras (6ª Cía `#111827`).
- 09-12 (`D95`, enmienda `D44`, conserva `D65`, `D31`, `D48`, `SIS-UI-01`): con `≥ 2` maydays simultáneos sobre el mapa, patrón **Hero Prioritario + Cola Compacta Persistente (`1 + N-1 Rail`)** con techo combinado `≤ 270 px`, botón táctil `[Centrar]` en el mapa, promoción + centrado en 1 tap desde la cola y `Reconocer` 1-tap, evitando ocultar el mapa y el colapso vertical en `Personal`/`RF`/`Pantalla 2`.
- 09-12 (`D96`, complementa `D34`, `D39`, `D89`, `D92`): interfaz adaptable en Svelte 5 nativo (Fases 1A–1B en V1; Fase 1C macros nombrados/reordenamiento libre en Post-V1): `Especialidades.abreviatura` y `# baliza` en `FirefighterRow`, reloj/fecha en `TopBar` respetando `SW-SEG-01`, `ResizeObserver` con rAF en `Mapa`, disposición vertical `h-screen` con tarjetas por compañía/cuadrilla en retrato y divisor táctil `PointerEvents` (`44 px`) con 3 presets (`Estándar`, `Mapa+`, `Lista+`) en `localStorage`.

### Archivos de Figma vigentes (cuenta de estudiante, plan Education, desde el 30-11)
- Diseño: https://www.figma.com/design/e38bkKlFG118V1hscooSuY con páginas Tokens, Componentes, Pantallas, Prototipo y Archivo; colección Color con modos Claro y Oscuro.
  - Componentes (página Componentes): Fila de bombero (7 estados), Encabezado de cuadrilla (normal y pasó rotación), Botón (primario, secundario, alarma; 44 px), Alarma de mayday (activo, reconocido, cancelado por bombero) y Barra superior (gateway conectado o sin enlace; modo sombra como propiedad).
  - Pantallas: "Operación · forestal · claro" y "· oscuro" (1280 × 800) con 20 bomberos en 5 grupos; el mapa es un marcador pendiente de U3.
- Flujos: https://www.figma.com/board/1hSftBJJaghMY7wShFlVEv con el mapa de pantallas (incluye enlace previo, verificación al recargar y enlace de nodos tardíos) y el diagrama de estados del bombero.
- Límites verificados: 200 llamadas al día al conector según la documentación de Figma; 5 páginas y 2 modos funcionan.
- Cuenta anterior (Starter, solo referencia, no usar): diseño https://www.figma.com/design/VEHYz8mfDtId81Nf3uzcdL y FigJam https://www.figma.com/board/qetWSGUaaZjEiGmowDaEF4.

### Tokens (U2, actualizado 09-12 `D94` Carbón Neutro)
Primitivos (hex): gris/0 #FFFFFF, gris/50 #F4F5F7, gris/100 #E5E8EC, gris/300 #C2C2C2, gris/500 #737373, gris/700 #404040, gris/800 #202020, gris/900 #141414, gris/950 #0A0A0A; rojo-alarma/100 #FDE2E2, /300 #FF9A9A, /400 #F24A4A, /600 #D02626, /800 #701015, /900 #4A0B0E; rojo-institucional/600 #A3192E, /300 #E3586C; verde/100 #DDF3E3, /300 #6FD08B, /600 #1E7A34, /900 #0E3A1A; ambar/100 #FFF1CC, /300 #FFD166, /500 #F2A900, /800 #6E4700; azul/100 #DCE8FA, /300 #8AB4F8, /600 #1F5FBF, /800 #0B2A57.
Mapa oscuro (D94): `--mapa-fondo: #121212`, `--mapa-curva: #292929`, `--mapa-grilla: rgba(194, 194, 194, 0.16)`, `--mapa-quebrada: #1E3A5F`.

| Variable semántica | Claro | Oscuro |
|---|---|---|
| color/fondo/lienzo | gris/50 | gris/950 |
| color/fondo/superficie | gris/0 | gris/900 |
| color/fondo/superficie-alt | gris/100 | gris/800 |
| color/texto/primario | gris/950 | gris/0 |
| color/texto/secundario | gris/700 | gris/300 |
| color/borde/suave | gris/300 | gris/700 |
| color/borde/fuerte | gris/700 | gris/300 |
| color/accion/primaria | azul/600 | azul/300 |
| color/accion/sobre-primaria | gris/0 | gris/950 |
| color/identidad/institucional | rojo-institucional/600 | rojo-institucional/300 |
| color/estado/ok/relleno y /texto | verde/600 | verde/300 |
| color/estado/alerta/relleno | ambar/500 | ambar/300 |
| color/estado/alerta/fondo | ambar/100 | `#3D2800` |
| color/estado/alerta/texto | ambar/800 | ambar/100 |
| color/estado/alerta/sobre-relleno | gris/950 | gris/950 |
| color/estado/sin-reporte/trazo | gris/500 | gris/300 |
| color/estado/sin-reporte/texto | gris/700 | gris/300 |
| color/estado/mayday/relleno | rojo-alarma/600 | rojo-alarma/400 |
| color/estado/mayday/fondo | rojo-alarma/100 | rojo-alarma/900 |
| color/estado/mayday/texto | rojo-alarma/800 | rojo-alarma/300 |
| color/estado/mayday/sobre-relleno | gris/0 | gris/950 |

Números: espacio xs 4, sm 8, md 12, lg 16, xl 24, 2xl 32; radio sm 4, md 8, lg 12, completo 999; tamaño toque-minimo 44, fila 28, indicador 12. Código web: var(--nombre-con-guiones).

Estilos de texto (Inter): Alarma/Titulo Bold 28/34; Alarma/Detalle Medium 18/24; Barra/Titulo Semi Bold 18/24; Cuadrilla/Encabezado Semi Bold 16/20; Fila/Nombre Medium 16/20; Fila/Dato Regular 14/20; Etiqueta/Insignia Semi Bold 12/16; Boton/Texto Semi Bold 16/20.

### Componentes (U2, actualizado 09-12)
- Fila de bombero: 480 × 30 px min; indicador de 12 px, estrella de líder (booleana), código radial o `# baliza`, nombre (se corta con "…"), siglas de especialidad (`Especialidades.abreviatura`, D92), insignia de estado, último latido y desplegado. Estados: OK, Sin reporte, Inmóvil, Térmica, Batería baja, Mayday, Cancelado por bombero. El estado nunca depende solo del color: cada alerta lleva texto y forma.
- Encabezado de cuadrilla: 480 × 32 px; cuadrilla y tarea en texto libre, desplegado; "Pasó rotación" en ámbar con insignia "Rotar".
- Botón: 44 px de alto mínimo; Primario (uno por vista), Secundario, Alarma (solo dentro de la alarma de mayday).
- Alarma de mayday: etiqueta grande, bombero y cuadrilla, posición UTM con distancia y rumbo desde el PM, compañeros más cercanos; Activo (borde grueso, "Reconocer"), Reconocido y Cancelado por bombero (borde punteado), ambos con "Cerrar mayday" y botón "Centrar" en mapa (`D95`). Con `≥ 2` maydays, modo **Hero + Cola Compacta (`1 + N-1`)** acotado en altura con 1-tap `Reconocer` y promoción al Hero.
- Barra superior: 56 px; franja de identidad institucional, botón Cuerpo, incidente y tiempo transcurrido, reloj/fecha actual (`D96`), aviso de modo sombra, contadores, enlace gateway–servidor y perfil.

### Pantalla de operación forestal (actualizada 09-12 `D95`–`D96`)
- Vista partida por defecto a 1280 × 800 (20 bomberos sin scroll, `SIS-UI-01`): barra superior; columna izquierda con la pila de mayday acotada arriba y el mapa debajo; lista de personal de 480 px a la derecha (ajustable mediante divisor táctil Svelte 5 y 3 presets en `localStorage`).
- En orientación retrato/vertical (`< 1024 px` o `alto > ancho`, ej. tablet `800×1280`): mapa arriba + divisor vertical + panel de personal abajo mostrando compañías/cuadrillas en tarjetas en grilla (`grid-cols-2`).
- Aprobado por el autor el 01-12: la alarma de mayday va sobre la columna del mapa y no a todo el ancho. Razón: a todo el ancho, los 20 bomberos dejan de caber sin desplazamiento (`SIS-UI-01`). Con `≥ 2` maydays se acota mediante `1 + N-1` (`D95`).
- Contadores de la barra: OK, en alerta (sin reporte, inmóvil, térmica, batería baja) y mayday. Desde el 01-12 (D66), el de mayday cuenta las alarmas sin cerrar, también las de un nodo no identificado o sin incidente, y "en alerta" no incluye T_zona ni equipos sin enlazar.
- "Sin reporte" en el mapa: círculo punteado en la última posición conocida, con su antigüedad.
- Nodo "sin enlazar" visible en la vista operativa, con acción para enlazarlo y armar su cuadrilla (SW-ASG-05).
- Repetidores con batería y alimentación; puesto de mando marcado.

### Brechas por resolver en el diseño (también en el Anexo H de la ERS)
- Mapa (U3): topográfico offline, grilla UTM, marcadores por estado, recorrido, repetidores y PM.
- Pantallas que faltan: perfil (SW-UI-02), enlace previo (SW-UI-07, SIS-UI-05, SIS-CON-07, SW-INT-03), armar cuadrilla, cierre de mayday con "Confirmado por", vista técnica de RF (SW-UI-03), cierre y exportación, reproducción.
- Selector de rotación (T_zona) y de recorrido (T_rastro): ubicación en la pantalla por definir.
- V2, fuera del foco actual: registro manual de entrada y salida de estructuras (SIS-UBI-08).
- Audio del beep: en la app de la tablet lo resuelve un ajuste nativo (D40). En el navegador de la laptop, desbloquearlo al elegir el perfil y, al recargar, mostrar un chip "Activar sonido" (A20 del plan del prototipo; por verificar; pendiente en el Anexo H).
- Patrones de vibración o tono distintos para "mayday enviado" y "mayday cancelado": propuesta pendiente del autor (SIS-UI-03).

### Preguntas abiertas
- T_zona por defecto, mínimo de integrantes de una cuadrilla, zona UTM y dígitos: validar en la reunión con el GTO (ver **Pendientes y Validación GTO** en Notion).
- Resueltas el 30-11 las preguntas del plan del prototipo que tocaban la interfaz (docs/plan-prototipo-ci.md, sección 9): prioridad del estado mostrado (D43), maydays simultáneos apilados (D44) y chip "Activar sonido" en la laptop tras recargar (D45). "Sin reporte" se marca a los 135 s, con la antigüedad del último contacto siempre visible (D42).

### Plan de desarrollo UX (adoptado 29-11, D30)
Alineado con el calendario de **Hitos y Tareas** en Notion. Toda prueba con personas espera G0.

| Etapa | Cuándo | Qué | Herramientas | Estado |
|---|---|---|---|---|
| U0 Preparación | dic, sem 1 | Archivos de diseño y FigJam en la cuenta de estudiante | Conector Figma | Hecho 30-11 |
| U1 Flujos | dic | Mapa de pantallas y estados del bombero; recorrido del CI en un forestal | FigJam, design:user-research para T0.6 | Diagramas hechos; falta el recorrido del CI y la aprobación del autor |
| U2 Sistema visual | dic–ene | Tokens claro y oscuro, 5 componentes base | design:design-system, figma-generate-library, design:accessibility-review | Base hecha 30-11; faltan componentes de mapa, selectores y formularios |
| U3 Pantallas | ene | Perfil, enlace previo, operación (primera versión hecha), armar cuadrilla, cierre de mayday, vista técnica de RF, cierre y exportación, reproducción, estados de error | figma-generate-design, design:design-critique, design:ux-copy | En curso |
| U4 Prototipo clicable | feb (tras G0) | Prueba formativa con 2–3 bomberos; no cuenta como SUS | Prototipo de Figma, design:research-synthesis | Pendiente |
| U5 Traspaso e implementación | feb–mar (T1.4) | Interfaz web y app de la tablet con datos simulados; lectura a 1 m y al sol. Se construye con el plan del prototipo (docs/plan-prototipo-ci.md, fases P0–P8) | design:design-handoff, figma-design-to-code, frontend-design, ux-ui-audit | Pendiente |
| U6 Evaluación | may–jun (T6.2) | 5 o más CI; SUS y NASA-TLX | Docs, design:user-research, design:research-synthesis | Pendiente |

### Restricciones heredadas
- Sin internet ni red celular; página local servida por la laptop del puesto de mando (SW-UI-01, SIS-INT-01).
- Mapas descargados previamente; fuera de cobertura, grilla UTM (SW-UI-04).
- Mayday en < 10 s de extremo a extremo (SIS-CON-02).
- SUS ≥ 70 con 5 o más CI o capitanes (SIS-UI-02).
