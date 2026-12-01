# Cambios a la ERS: D47 a D50 (aprobados por el autor el 01-12-2026)

Respuestas del autor a las preguntas abiertas de P1 (plan del prototipo, sección 10). Están **aprobadas** y todavía no llegan a la exportación (`docs/especificacion-requerimientos.md`); mientras tanto, prevalecen sobre ella. El autor las pasa a la ERS viva. La numeración D47–D50 es tentativa: si la ERS viva ya usa esos números, se corren.

## Anexo F: decisiones nuevas

| ID | Decisión | Alternativas descartadas | Motivo | Estado |
|---|---|---|---|---|
| D47 | Un paquete de un nodo no registrado se recibe y se guarda, y sus alertas (incluido el mayday) llegan a la interfaz. El CI identifica qué equipo es y a quién pertenece, según un protocolo para estos casos (`docs/protocolo-nodo-no-identificado.md`, en propuesta) | Descartar el paquete; darlo de alta automáticamente con una etiqueta inventada | Un mayday no se pierde por un problema de registro; la identidad la confirma una persona | Aprobada por el autor 01-12; el protocolo, por aprobar |
| D48 | Un mayday recibido sin incidente abierto se acepta y se gestiona igual (reconocer, cerrar con "Confirmado por") | Ignorarlo hasta que se abra un incidente | Una emergencia no espera a la apertura formal del incidente | Aprobada por el autor 01-12 |
| D49 | No se puede cerrar un incidente con maydays sin cerrar, sean activos, reconocidos o cancelados por el bombero, incluidos los que llegaron sin incidente | Cerrar igual y dejar la alarma abierta (lo que hacía la maqueta) | Precisa D31: el mayday solo se cierra con "Emergencia superada"; cerrar el incidente no puede esconderlo | Aprobada por el autor 01-12. Inf.: "activos" se interpreta como "sin cerrar" según D31 |
| D50 | Cada mayday lleva un id aleatorio de 32 bits que el wearable genera en cada activación y repite en todas sus copias (reintentos, repeticiones cada T_latido y difusión de respaldo) y en su cancelación. El servidor identifica cada mayday por (node_id, mayday_id) y aplica cuatro reglas: (1) mayday con clave nueva, alarma nueva; (2) mayday con clave conocida, es una copia: no crea otra alarma ni reabre una cerrada; (3) cancelación con clave conocida, cancela esa alarma y ninguna otra, y si ya está cerrada no cambia nada; (4) cancelación de un mayday que nunca llegó, crea la alarma ya "cancelada por bombero", que se cierra con "Confirmado por" (D31) | Contador por equipo (repite ids si se reinicia sin guardarlo en flash); hora GNSS de la activación (falla sin fix o sin hora); sin id, asociando la cancelación a la alarma abierta del equipo | Una copia atrasada de la cancelación de un mayday anterior no puede cancelar uno nuevo del mismo bombero; las copias no duplican banners ni reabren alarmas; permite medir SIS-CON-02 con la primera copia | Aprobada por el autor 01-12; precisa B2, D28 y D31 |

## Anexo B2: cambios que siguen de D50

| Mensaje | Cambio |
|---|---|
| Mayday | El campo "id" es un entero aleatorio de 32 bits por activación; se repite igual en todas las copias |
| Cancelación de mayday | "id del mayday" es el mismo de la activación que cancela |

## Anexo B3: cambios que siguen de D47, D48 y D50

| Tabla | Cambio |
|---|---|
| evento | Campo nuevo `node_id` (origen, tal como llegó). `dispositivo_id` puede quedar vacío si el node_id no estaba registrado; se completa una sola vez al identificar el nodo. Los demás campos no cambian nunca |
| alarma | Campo nuevo `mayday_id` (D50), con (`node_id`, `mayday_id`) única. Campo nuevo `node_id` (origen). `dispositivo_id` puede quedar vacío hasta la identificación (D47). `incidente_id` puede quedar vacío (D48). `cancelado_por` guarda el node_id del equipo que canceló |

## Requisitos

Sin cambios en el texto de los requisitos vigentes. Un requisito nuevo para el nodo no identificado se propone en el protocolo (pregunta 4) y queda por aprobar.
