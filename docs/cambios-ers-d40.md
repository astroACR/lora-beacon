# Cambios pendientes para la ERS viva: D40 (cliente de la tablet y operación sin red)

Aprobado por el autor el 30-11-2026. Hay que aplicarlo en la ERS viva (https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD). Después se regenera la exportación `docs/especificacion-requerimientos.md` y **se borra este archivo**.

## 1. Control del documento → tabla "Revisiones" (fila nueva al final)

| Versión | Fecha | Cambio | Autor del cambio |
| --- | --- | --- | --- |
| 0.2 | 30-11-2026 | D40: app Android para la tablet y navegador en `localhost` para la laptop, sin certificados ni dominio; SW-UI-01 reescrito; SIS-INT-04 nuevo (pérdida del enlace interfaz–servidor); H.1 ajustado | Autor, redactado con asistencia de Claude |

## 2. Sección 4: párrafo inicial (conteo)

Antes: "La especificación tiene 115 requisitos vigentes: 57 del sistema (este capítulo), 22 de hardware y 36 de software (…); 98 son de V1, 9 de V2 y 8 de V3."

Después: "La especificación tiene 116 requisitos vigentes: 58 del sistema (este capítulo), 22 de hardware y 36 de software (…); 99 son de V1, 9 de V2 y 8 de V3."

(El texto entre paréntesis queda igual.)

## 3. Sección 4.7: fila nueva después de SIS-INT-03

| ID | Requisito | Ver. | Verif. | Conf. | Estado | Traza |
| --- | --- | --- | --- | --- | --- | --- |
| SIS-INT-04 | CUANDO la interfaz pierda la conexión con el servidor local, LA INTERFAZ DEBE indicarlo dentro de 5 s con el tiempo transcurrido, en un aviso distinto del de SIS-INT-03, marcar como antiguos los datos que siguen en pantalla y, al reconectarse sola, traer las actualizaciones pendientes. | V1 | E | Inf. | Propuesto | NEC-01, NEC-10; D40 |

## 4. Sección 7.3: reemplazar la fila de SW-UI-01

Antes:

| SW-UI-01 | LA INTERFAZ DEBE servirse desde el servidor local por la red WiFi local y funcionar en el navegador de la laptop y de una tablet, sin internet. | V1 | D | Inf. | Propuesto |

Después:

| ID | Requisito | Ver. | Verif. | Conf. | Estado |
| --- | --- | --- | --- | --- | --- |
| SW-UI-01 | EL SERVIDOR LOCAL DEBE entregar los datos y recibir las acciones de la interfaz por la red WiFi local, sin internet ni red celular. LA INTERFAZ DEBE funcionar en el navegador de la laptop del servidor y en una app Android instalada a mano en la tablet, que trae la interfaz incluida y encuentra el servidor en la red local sin que nadie escriba una dirección (D40). | V1 | D | Inf. | Propuesto |

## 5. Anexo D: matriz de trazabilidad

En la fila "NEC-01 Quién está y desde cuándo", columna "Requisitos del sistema", cambiar "SIS-INT-03" por "SIS-INT-03, 04".

En la fila "NEC-10 Sin internet", columna "Requisitos del sistema", cambiar "SIS-INT-01" por "SIS-INT-01, 04".

## 6. Anexo F: párrafo inicial y fila nueva

En el párrafo inicial, cambiar "y nueve del 30-11-2026" por "y diez del 30-11-2026".

Fila nueva al final de la tabla:

| ID | Decisión | Alternativa descartada | Motivo | Estado |
| --- | --- | --- | --- | --- |
| D40 | Clientes de la interfaz sin certificados ni dominio. La laptop abre la interfaz en su navegador por `localhost`, que el navegador trata como contexto seguro. La tablet usa una app Android (Capacitor) con la misma interfaz de D39 incluida, instalada a mano. La app encuentra el servidor por mDNS en la red local, con un código QR que muestra la laptop como respaldo y la dirección escrita como último recurso. Pantalla encendida y audio sin toque previo por funciones nativas de la app. La API publica su versión y la app avisa si no es compatible. | Navegador de la tablet por HTTP sin service worker; HTTPS con CA local instalada en cada tablet; dominio propio con certificado público y DNS local | Funciona sin internet ni en operación ni en mantenimiento (un certificado público exige renovarlo con internet cada ~60 días). No requiere controlar las IP ni los certificados de las tablets. La app trae la interfaz, así que muestra el estado sin conexión si cae el servidor | Aprobada por el autor 30-11; precisa D39 y SW-UI-01 |

## 7. Anexo H.1: pendientes

Marcar como resuelto:

- [x] Elegir entre interfaz sin service worker y HTTPS con una CA local: resuelto el 30-11 con D40 (app Android para la tablet, `localhost` para la laptop).

Cambiar "Verificar en la PWA que el beep suena desde el primer mayday" por "Verificar en la app de la tablet y en el navegador de la laptop que el beep suena desde el primer mayday".

Agregar:

- [ ] Verificar el router o hotspot del puesto de mando: equipo, quién lo administra y si tiene conexión 4G. El sistema puede compartirlo, pero no debe depender de su internet (docs/informacion-por-validar.md).
- [ ] Verificar que los plugins de la app (descubrimiento mDNS, lector QR) funcionen sin internet. Algunos lectores descargan su modelo la primera vez.

## 8. Anexo H.3: registro de cambios (fila nueva al final)

| Fecha | Versión | Cambio |
| --- | --- | --- |
| 30-11-2026 | 0.2 | D40 (app Android con Capacitor para la tablet, `localhost` para la laptop, descubrimiento por mDNS con QR de respaldo, sin certificados ni dominio; precisa D39). SW-UI-01 reescrito. SIS-INT-04 nuevo: aviso de pérdida del enlace interfaz–servidor (116 vigentes: 58 del sistema; 99 de V1). Anexo D ajustado (NEC-01, NEC-10). H.1: interfaz y HTTPS resuelto; nuevos pendientes de router del PM y plugins sin internet |
