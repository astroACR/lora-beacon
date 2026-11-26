# CLAUDE.md: LoRa Beacon

Proyecto de título (tesis de investigación aplicada, individual, ~12 meses, con orientación a llevarlo al sector productivo). El autor es bombero voluntario y tiene acceso a su compañía para pruebas.

**Problema:** dar al comandante del incidente (CI) contabilidad automática del personal y a los equipos RIT una herramienta para encontrar a un bombero caído. Complementa el SCI y el PASS; no los reemplaza.

**Arquitectura (decidida):** un wearable **autónomo** (sin teléfono ni radio) con tres capas:
- **A. Contabilidad:** latido, mayday e inmovilidad por Meshtastic sobre LoRa 915–928 MHz (región ANZ, ≤ 27 dBm EIRP, canal privado), más un **ancla de acceso** (BLE + UWB) que registra entradas y salidas en estructurales.
- **B. Ubicación gruesa:** GNSS en forestal; en estructural, último fix + ancla + piso por barómetro diferencial.
- **C. Búsqueda RIT tipo AirTag:** LoRa para acercarse; UWB (distancia TWR + ángulo PDoA, kits Qorvo) para los últimos metros, activado por mayday.

Software: gateway en Python (`meshtastic` + SQLite) en el carro y una PWA local para la tablet del CI. Hardware: plataforma de desarrollo RAK WisBlock (RAK4631) y T1000-E al inicio, PCB propia (KiCad) después. Módulo en pechera o arnés del ERA (casco descartado por MSA), carcasa ULTEM 9085 y ensayos en horno (Clases Térmicas I y II de NIST) antes de la casa de humo.

**Contexto operativo:** 1 compañía (~70 voluntarios, 20 por incidente), ERA MSA G1/M7, GTO forestal, casa de humo con fuego real y cuartel de 3 pisos. La universidad tiene laboratorio con horno. Distancias: forestal > 200 m; estructural ≤ 50 m (domicilio) y ≤ 100 m (industria).

**Hipótesis:** H1 entrega de posiciones forestales ≥ 95 %; H2 ancla ≥ 99 % vs control manual; H3 RIT con UWB más rápido (A/B); H4 piso correcto ≥ 90 %; UX con SUS ≥ 70.

**Pendientes:** comité de ética, autorización de la comandancia, respuesta de MSA y del fabricante del chaquetón, permiso experimental de SUBTEL para UWB fuera del laboratorio.

**Cómo trabajar en este proyecto:** corrige las ideas incorrectas, cita fuentes y marca la confianza (verificado, inferencia, por verificar). No cambies decisiones ni alcance sin preguntar.

## Documentos de referencia

- Plan completo: `docs/plan-de-desarrollo.md` (requisitos R1–R16, decisiones D1–D8, tareas con criterio de aceptación).
- Hallazgos de investigación: `docs/resumen-investigacion.md`.
- Presupuesto y hardware comprado: `docs/presupuesto/`.

## Instrucciones para agentes de coding

- Ejecuta las tareas en el orden de la sección 8 del plan; no adelantes fases. Trabaja una fase por sesión.
- No cambies decisiones (sección 6) ni alcance (sección 3) sin consultar al usuario.
- Si algo es ambiguo o está en Pendientes (sección 11), detente y pregunta en vez de asumir.
- Al terminar cada tarea, verifica su criterio de aceptación, marca su casilla en el plan y anota desviaciones o hallazgos.
- Sin nube: Python estándar + `meshtastic` + lo mínimo para la web.
- Nunca uses el canal por defecto de Meshtastic; potencia LoRa ≤ 27 dBm EIRP (región ANZ trae 1 W por defecto).
- Los datos de pruebas pueden contener datos personales de voluntarios: no los subas al repositorio (ver `.gitignore`).
- El modo sombra debe verse en la interfaz: nadie decide con el sistema durante la validación.
