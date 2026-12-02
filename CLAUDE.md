# CLAUDE.md: LoRa Beacon

Proyecto de título (tesis aplicada, individual, dic 2026–nov 2027, UNAB) con orientación a producto. El autor, Diego Acuña, es bombero voluntario.

Sistema autónomo, sin internet, que le da al comandante del incidente (CI) la contabilidad automática del personal desplegado: quién está, desde cuándo, en qué estado y con qué tarea. Complementa el SCI y el PASS; no los reemplaza. El alcance crece por versiones: V1 forestal (prioridad), V2 estructural y V3 búsqueda RIT.

## Lee primero

1. `docs/contexto-proyecto.md`: estado actual, arquitectura, pendientes y lista de documentos.
2. `docs/especificacion-requerimientos.md`: copia de trabajo de la ERS (ISO/IEC/IEEE 29148). Requisitos, decisiones D1–D80 (Anexo F) y pendientes (Anexo H).
3. `docs/hitos-v1-v2-v3.md`: calendario por fases y catálogo de tareas (T0.1–T7.1) con criterio de aceptación.
4. Software del servidor local y la interfaz del CI (T1.2–T1.4): `docs/plan-prototipo-ci.md` (stack D39, ajustes a la maqueta y fases P0–P8). El prompt de cada sesión está en `docs/prompt-prototipo-ci.md`.
5. Firmware de los nodos (T1.1, T1.6 y la parte de firmware de T1.5, T5.4 y G1): `docs/plan-firmware.md` (fork como submódulo `firmware/`, compilación, configuración versionada, pruebas de banco B-01 a B-11 y fases FW0–FW7; D69–D73). El prompt del chat de firmware está en `docs/prompt-firmware.md`.

Según la tarea: `docs/handoff-ui.md` (interfaz del CI), `docs/handoff-pcb-revb.md` (PCB Rev B), `docs/handoff-firmware.md` (lo que el servidor espera del firmware), `docs/prompt-firmware.md` (prompt del chat de firmware), `proto/lorabeacon.proto` (formato de los mensajes propios, D62), `docs/presupuesto/` (costos), `docs/informacion-por-validar.md` (preguntas al GTO), `docs/brainstorming.md` (fuera de alcance).

**Jerarquía.** La ERS manda sobre los demás documentos. Tiene dos copias: la viva (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD) y la del repositorio (`docs/especificacion-requerimientos.md`). Cuando el autor aprueba una decisión, el agente la registra en la copia del repositorio: fila nueva en el Anexo F, los cambios que arrastra (requisitos, anexos, H.1) y una fila en Revisiones y en H.3 marcada "pendiente de conciliar con la ERS viva". El autor la concilia con la viva. Si las dos copias difieren en algo que no está marcado así, pregunta. Los demás archivos de `docs/` que vienen del proyecto "LoRa Beacon" de claude.ai son copias; si difieren, manda el proyecto.

## Cómo trabajar

- Corrige las ideas incorrectas, cita fuentes y marca la confianza: verificado, inferencia o por verificar.
- No cambies decisiones ni alcance sin preguntar. Cada decisión nueva va como fila nueva en el Anexo F de la ERS; nunca se edita una decisión existente.
- Los requisitos no dependen de la plataforma: un hardware nuevo es una ficha nueva (Anexo A), no requisitos nuevos.
- Español chileno con "tú".

## Instrucciones para agentes de coding

- Trabaja por tarea del catálogo de hitos y respeta el orden de fases; no adelantes fases.
- Servidor local e interfaz: una fase de `docs/plan-prototipo-ci.md` por sesión. Al cerrarla, marca su casilla (sección 8) y anota desviaciones en la sección 10.
- Si algo es ambiguo o está en el Anexo H de la ERS o en la sección 9 del plan del prototipo, detente y pregunta en vez de asumir.
- Al terminar una tarea, verifica su criterio de aceptación y anota desviaciones o hallazgos.
- Stack (D39): `server/` con FastAPI + uvicorn + aiosqlite (sin ORM, migraciones SQL con `PRAGMA user_version`) + `meshtastic` + `utm`; `web/` con Svelte 5 + Vite + TypeScript + Tailwind v4 + MapLibre GL/PMTiles; SSE + REST. Sin nube ni CDN: nada se pide fuera de la red local, ni en operación ni en mantenimiento. Cualquier dependencia nueva se justifica.
- Clientes (D40): la laptop abre la interfaz en `http://localhost`; la tablet usa una APK de Capacitor (en `web/android/`) con la misma interfaz incluida, que encuentra el servidor por mDNS (`zeroconf`) con un QR de respaldo. Sin certificados ni dominio. La llave de firma de la APK nunca va al repositorio.
- El estado de los bomberos lo calcula el motor del servidor; la interfaz no lo deriva.
- La maqueta (`artifacts/`) se eliminó el 02-12-2026, tras aprobar el autor la paridad visual de P5; queda en el historial de git (`git show 056d5ff:artifacts/maqueta-ci-referencia.html`). La referencia visual es ahora la interfaz implementada en `web/`, con los tokens U2 en `web/src/lib/styles/tokens.css` y en `docs/handoff-ui.md`.
- Firmware basado en Meshtastic 2.7.26 (D21), región ANZ, preset MediumFast (D19). Nunca uses el canal por defecto; potencia LoRa ≤ 27 dBm EIRP (ANZ trae 1 W por defecto). Los mensajes propios van en el puerto 300 con el formato de `proto/lorabeacon.proto` (D60–D62); ese archivo es el contrato entre el firmware y el servidor y no se cambia sin una decisión nueva.
- Selector de 2 posiciones (D37): nodo e infraestructura; en infraestructura es gateway solo con conexión USB de datos al servidor local, si no es repetidor.
- Los datos de pruebas pueden contener datos personales de voluntarios: no los subas al repositorio. La BD y las exportaciones viven en `data/` (ignorada; ver `.gitignore`). La clave del canal va en `*.local.*` o en una variable de entorno, nunca versionada.
- El modo sombra debe verse en la interfaz: nadie decide con el sistema durante la validación.
