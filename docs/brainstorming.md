# Brainstorming (ideas fuera del alcance actual)

Ideas útiles que no entran en el alcance vigente. No son requisitos ni decisiones: para entrar al alcance necesitan una decisión del autor en el Anexo F de la ERS (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD).

## Modo evacuación con pase de lista (PAR)
- Origen: 30-11-2026, chat de UI. En forestal un mayday puede obligar a escapar a pie o en vehículo.
- Idea: activar "evacuación" para una cuadrilla o todo el incidente; la interfaz muestra quién llegó a la zona segura o al vehículo y quién falta, como un pase de lista automático.
- Depende de: zonas de seguridad marcadas en el mapa (abajo).

## Zonas de seguridad y rutas de escape (LCES)
- Origen: 29–30-11-2026. Fuera de V1 por decisión del autor (D33).
- Contexto: las define cada cuadrilla en terreno según LCES y su efectividad cambia continuamente (NWCG).
- Opciones evaluadas:
  - (a) El líder informa por radio y quien opera la tablet marca un punto con nombre, hora y ruta en texto.
  - (b) El líder marca su posición actual con un gesto del wearable. Riesgo: un tercer gesto en el mismo botón que el mayday y su cancelación.
  - (c) El CI precarga zonas conocidas al abrir el incidente (caminos, cortafuegos, áreas quemadas).
- Uso posible: mostrar en la alarma de mayday la zona segura más cercana y su distancia.

## Ancla de acceso (entradas y salidas automáticas en estructuras)
- Origen: plan original (capa A, decisión D5). Pasó a brainstorming el 30-11-2026 por baja factibilidad física, según el autor (D38).
- Idea original: un nodo fijo en cada acceso de la estructura detecta el paso de un wearable (escaneo BLE + compuerta UWB a menos de 2 m) y registra entrada o salida, hora y acceso; también servía de referencia de presión para el piso.
- Lo que la reemplaza en la tesis: registro manual de entrada y salida en la tablet (SIS-UBI-08); la hipótesis H2 (≥ 99 % de cruces correctos) salió de la tesis.
- Dificultades conocidas (inferencia): saber el sentido del paso con un solo punto, varios accesos por estructura, dónde fijarlo rápido en un incendio real y la variación de la señal con humo, calor y cuerpos.
- Requisitos retirados de la ERS: SIS-UBI-04, HW-UBI-03 y HW-UBI-04.

## Dominio propio con certificado público (HTTPS en la red local)
- Origen: 30-11-2026, chat del prototipo. Descartado para V1 por D40: la tablet usa una app Android y la laptop `localhost`.
- Idea: un nombre fijo (por ejemplo `pm.<dominio>.cl`) con certificado de Let's Encrypt obtenido por el desafío DNS-01, resuelto a la laptop por el DNS local del router del PM. Cualquier navegador lo aceptaría sin instalar nada, con service worker y Wake Lock.
- Por qué no ahora: el certificado dura 90 días (Let's Encrypt anunció bajarlo a ~45) y se renueva con internet. Es una dependencia de red que choca con SIS-INT-01, y si vence, el navegador bloquea la página en pleno incidente.
- Cuándo reconsiderarlo: si el producto necesita que cualquier dispositivo, incluido un iPad, abra la interfaz sin instalar una app.

## Multiples Pantallas (incorporada al alcance V1, D89)
- Incorporada al alcance V1 el 03-12-2026 mediante la decisión D89 (ver `docs/especificacion-requerimientos.md`, Anexo F).
- En un caso ideal, el programa deberá permitir funcionar con una pantalla compartida, con una unica pantalla permanente SI O SI mostrando el mapa o la UX de pantalla principal y la otra pantalla disponible mostrando los Paneles 2 y 3. (Caracterizados en la siguiente idea.) Quizas permitir el funcionamiento sincronizado entre la tablet y la laptop, montando un servidor temporal en el router para permitir que se comuniquen la tablet y la laptop. En ese caso de uso la tablet mostraría el mapa de manera permanente y la laptop vería los otros paneles, y con esto se llega a la siguiente idea:

## Paneles (incorporada al alcance V1, D89)
- Incorporada al alcance V1 el 03-12-2026 mediante la decisión D89 (ver `docs/especificacion-requerimientos.md`, Anexo F).
- Panel 1: Mapa principal / Pantalla UX actual.
- Panel 2: Asignacion de Personal, dividir en tarjetas las cuadrillas, con informacion de asignacion. Y permitir la asignacion de cuadrillas desde la lista de dispositivos utilizando drag & drop.
- Panel 3: Panel RF, para ver la informacion técnica de transmision de los dispositivos (este panel ya existe.)