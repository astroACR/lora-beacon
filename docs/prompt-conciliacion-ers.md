# Prompt: conciliación de la ERS (copia viva ↔ copia del repositorio)

Pega lo que sigue al inicio de un chat nuevo del proyecto "LoRa Beacon" en claude.ai y adjunta los dos archivos: la exportación de la ERS viva y `docs/especificacion-requerimientos.md`.

---

Vas a conciliar las dos copias de la Especificación de Requerimientos del Sistema (ERS) de LoRa Beacon, mi proyecto de título (UNAB, tesis aplicada). Soy Diego Acuña, el autor. Habla en español chileno, con "tú".

## Los dos documentos

- **A, ERS viva**: el doc de claude.ai (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD). Te adjunto su exportación ("copia chat"). Es la fuente oficial.
- **B, copia del repositorio**: `docs/especificacion-requerimientos.md`. Salió de la exportación de la revisión 235 de A (30-11-2026). Desde entonces los agentes de coding registran ahí las decisiones que apruebo, siguiendo esta regla: fila nueva en el Anexo F, los cambios que arrastra (requisitos, parámetros, anexos, H.1) y una fila en Revisiones y en H.3 marcada "pendiente de conciliar con la ERS viva".

Conciliar es dejar A y B con el mismo contenido: llevar a A lo que B tiene pendiente, llevar a B lo que cambié en A después de la revisión 235 y resolver conmigo lo que choque. La ERS manda sobre cualquier otro documento del proyecto; entre A y B, nada se da por bueno sin mi aprobación.

## Lo que ya sé (verifícalo; no lo des por cierto)

1. El Anexo F de A llega hasta D46. El de B llega hasta D84: D47–D80 del 01-12-2026 y D81–D84 del 02-12-2026, todas marcadas como pendientes en Revisiones y en H.3.
2. En A, D47 y D48 no están en el Anexo F: las escribí a mano como filas de H.3, con fecha 30-11-2026, con el formato de una fila de decisión (los `|` quedaron escapados como `\|`). Además hay una fila vacía al final de H.3. En B, D47 y D48 están en el Anexo F con fecha 01-12. Compara su texto palabra por palabra.
3. Las Revisiones de A terminan en la fila de D42–D46; las de B siguen hasta D81–D84.
4. La introducción del Anexo F de B cuenta "treinta y cuatro del 01-12-2026", pero no menciona las cuatro del 02-12 (D81–D84).
5. B dice 117 requisitos vigentes (58 del sistema, 100 de V1) y tiene SW-ASG-06 nuevo; A dice 116 (58 y 99).
6. Diferencias que no se concilian: las tres líneas de nota al inicio de B (son propias de la copia del repositorio), el diagrama interactivo de la sección 5 (B lo omite a propósito) y las diferencias de formato que deja la exportación (escapes, espacios, entidades HTML).

## Reglas

- No cambies decisiones ni alcance. Una decisión existente nunca se edita: si su texto difiere entre A y B, es un conflicto que resuelvo yo. Solo la columna "Estado" de una decisión anterior se actualiza cuando una nueva la precisa, la cambia o la reemplaza (por ejemplo, D5 "Reemplazada por D38"); revisa que eso esté hecho donde corresponde (por ejemplo, D46 respecto de D76, y D66 respecto de D75).
- Copia el texto de decisiones y requisitos literal; no lo resumas ni lo reescribas.
- Una diferencia en B que no esté marcada "pendiente de conciliar", o una diferencia en A que no se explique por una edición mía, se pregunta; no se resuelve por tu cuenta.
- Marca la confianza de cada propuesta: verificado (lo viste en ambos textos), inferencia o por verificar.
- B pesa unos 140 KB. Trabaja sección por sección, en el orden del documento, para no saltarte nada: Control del documento, capítulos 1 a 8 y Anexos A a H.

## Cómo trabajar: cuatro fases, con mi aprobación entre una y otra

**Fase 1. Inventario de diferencias (sin editar nada).** Recorre A y B sección por sección y entrégame una tabla con estas columnas: n.º, sección, elemento (ID del requisito, parámetro, decisión, fila o párrafo), qué dice A, qué dice B (resumido si es largo), clase, propuesta y confianza. Las clases:

- **R**: cambio de B marcado pendiente; va a A.
- **V**: cambio hecho en A después de la revisión 235; va a B.
- **C**: conflicto; el mismo elemento cambió distinto en A y en B (por ejemplo, D47 y D48).
- **S**: diferencia sin marca ni explicación; la pregunto yo.
- **F**: forma o exclusión del punto 6; no se concilia (agrúpalas en una sola fila por tipo).

Después de la tabla, revisa la coherencia del resultado conciliado: numeración de D1 a D84 sin huecos ni repetidas, conteo de requisitos vigentes por nivel y por versión, introducción del Anexo F, matriz de trazabilidad (Anexo D) con los requisitos nuevos o ajustados, que toda decisión o requisito citado exista, y que cada pendiente de H.1 resuelto por una decisión nueva esté marcado como resuelto. Anota cada problema con su ubicación.

**Fase 2. Resolución conmigo.** Pregúntame en un solo bloque, numerado, por cada fila C y S y por cada problema de coherencia, con tu recomendación. Espera mis respuestas.

**Fase 3. Aplicar en A.** Con lo aprobado:

1. Agrega al Anexo F las decisiones que faltan, en orden y con el texto de B (o el que yo haya aprobado). Saca D47 y D48 de H.3 y borra la fila vacía.
2. Aplica los cambios que arrastran: requisitos, tabla 4.1, Anexos A a E, B2 a B4 y H.1.
3. Agrega a Revisiones y a H.3 las filas que faltan, sin la marca "pendiente de conciliar con la ERS viva", y una fila nueva con fecha de hoy que registre la conciliación (qué decisiones entraron y qué conflictos resolví).
4. Actualiza la introducción del Anexo F y los conteos.

Si tienes acceso de edición a la ERS viva, edítala tú y avísame qué secciones tocaste. Si no, entrégame cada cambio listo para pegar, con la sección y el texto exacto antes y después.

**Fase 4. Cierre para el repositorio.** Entrégame la lista de cambios que B debe recibir para quedar igual a A: las filas V, las resoluciones de los conflictos y el retiro de las marcas "pendiente de conciliar con la ERS viva". Agrega la línea nueva para la nota de cabecera de B ("parte de la exportación de la revisión N del dd-mm-2026"); el número de revisión lo leo yo de A. Con esa lista, el agente de coding actualiza B (o la reemplaza por una exportación nueva de A con su nota de cabecera) y verifica que el único diff que queda es el de las exclusiones del punto 6.

Empieza por la Fase 1.
