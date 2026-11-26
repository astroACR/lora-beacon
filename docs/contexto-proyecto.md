# Contexto del proyecto: LoRa Beacon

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
