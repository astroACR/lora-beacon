"""API del servidor local: REST + SSE (contrato B4; plan, sección 7).

* rutas.py: estado, eventos (SSE), salud, bitácora y las acciones de los operadores (X-Perfil).
* difusion.py: seq, historial para Last-Event-ID, pulso y monitor del enlace con el gateway.
* entidades.py: la foto del motor como entidades JSON (sin edades: horas y `ahora`).
* demo.py: /api/demo/*, solo con --demo (A18).
"""
